"""Importing Config contacts (organizations, their emails and domains) from a
.xlsx file.

- read_workbook(): the rows of the Emails and Domains tabs, as text. Any other
  tab is ignored.
- check_rows(): what saving would do with each row (new / exists / error /
  skipped). Only reads the DB.
- save_rows(): adds the "new" rows of a check, all in one commit.

The import only adds: nothing in Config is ever changed or deleted.
Organizations are matched with normalise_org_name, like the unique name index.
"""

import io
import re
from collections import defaultdict
from collections.abc import Collection
from typing import Any

import openpyxl  # type: ignore[import-untyped]
from sqlmodel import Session, col, select

from app.models.dmca.contact_import import (
    CheckedDomainRow,
    CheckedEmailRow,
    DomainRow,
    EmailRow,
    ImportCheck,
    ImportResult,
    ImportRows,
)
from app.models.dmca.enums import DomainRelation, EmailType, ImportRowStatus
from app.models.dmca.recipient import (
    Domain,
    DomainRecipient,
    Recipient,
    RecipientCreate,
    RecipientEmail,
    clean_org_name,
    normalise_org_name,
)
from app.crud.dmca.recipient import get_or_create_domain
from app.utils.links import extract_domain

# far more than the sheet needs; stops a huge file from tying up the server
MAX_ROWS_PER_TAB = 2000

EMAIL_COLUMNS = ["organization", "email", "type"]
DOMAIN_COLUMNS = ["domain", "role", "organization"]

EMAIL_TYPES = [t.value for t in EmailType]
ROLES = [r.value for r in DomainRelation]

# a light check: something@something.something, no spaces
_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class ImportFileError(ValueError):
    """The file can't be read as a contacts sheet. The message says why and is
    shown to the admin."""


# --- reading the file ---


def _text(value: Any) -> str:
    """A cell's value as trimmed text ("" for an empty cell)."""
    return "" if value is None else str(value).strip()


def _read_tab(sheet: Any, tab_name: str, columns: list[str]) -> list[dict[str, Any]]:
    """The tab's rows as {"row": sheet row number, column: text}, with columns
    found by the header row's names (any order, any case). Extra columns are
    ignored, empty rows skipped."""
    rows = sheet.iter_rows(values_only=True)
    header = [_text(cell).lower() for cell in next(rows, ())]
    missing = [c for c in columns if c not in header]
    if missing:
        raise ImportFileError(
            f"The {tab_name} tab is missing these columns: {', '.join(missing)}"
        )
    positions = {c: header.index(c) for c in columns}

    result: list[dict[str, Any]] = []
    # the header is row 1, so data starts at row 2
    for number, values in enumerate(rows, start=2):
        row = {
            c: _text(values[i]) if i < len(values) else "" for c, i in positions.items()
        }
        if not any(row.values()):
            continue
        result.append({"row": number, **row})
        if len(result) > MAX_ROWS_PER_TAB:
            raise ImportFileError(
                f"The {tab_name} tab has more than {MAX_ROWS_PER_TAB} rows"
            )
    return result


def read_workbook(data: bytes) -> ImportRows:
    """The rows of the file's Emails and Domains tabs. Raises ImportFileError if
    it isn't a .xlsx file or a tab or column is missing."""
    try:
        # read_only streams the rows; data_only gives a formula's value, not
        # the formula
        workbook = openpyxl.load_workbook(
            io.BytesIO(data), read_only=True, data_only=True
        )
    except Exception as e:
        # openpyxl raises many different errors for a broken or non-.xlsx file
        raise ImportFileError("This isn't a .xlsx file") from e

    try:
        tabs = {sheet.title.strip().lower(): sheet for sheet in workbook.worksheets}
        if "emails" not in tabs or "domains" not in tabs:
            raise ImportFileError("The file needs an Emails tab and a Domains tab")
        emails = _read_tab(tabs["emails"], "Emails", EMAIL_COLUMNS)
        domains = _read_tab(tabs["domains"], "Domains", DOMAIN_COLUMNS)
    finally:
        workbook.close()

    return ImportRows(
        emails=[EmailRow.model_validate(r) for r in emails],
        domains=[DomainRow.model_validate(r) for r in domains],
    )


# --- checking the rows ---


def check_rows(
    *,
    session: Session,
    rows: ImportRows,
    skip_emails: Collection[int] = (),
    skip_domains: Collection[int] = (),
) -> ImportCheck:
    """Each row cleaned up (trimmed, lowercased emails and domains), with what
    saving would do to it. skip_* are the sheet row numbers the admin unticked.
    Nothing is written."""
    # every organization in Config, by normalised name, e.g.
    # {"namecheap": <Namecheap>}. Config has at most a few hundred, so one query
    # loads them all. Names are unique, so there's one per name
    by_name = {
        normalise_org_name(r.name): r for r in session.exec(select(Recipient)).all()
    }

    emails = _check_emails(session, rows.emails, skip_emails, by_name)
    # organizations the import will create: those with a new email row.
    # A Domains row can only use an organization that's in Config or in here
    created = {
        normalise_org_name(row.organization)
        for row in emails
        if row.status == ImportRowStatus.new and not row.organization_exists
    }
    domains = _check_domains(session, rows.domains, skip_domains, by_name, created)
    return ImportCheck(emails=emails, domains=domains)


def _check_emails(
    session: Session,
    rows: list[EmailRow],
    skip: Collection[int],
    by_name: dict[str, Recipient],
) -> list[CheckedEmailRow]:
    # organization id -> name, for the error messages
    names_by_id = {r.id: r.name for r in by_name.values()}

    # who already owns each (address, type) in Config, e.g.
    # {("abuse@namecheap.com", "abuse"): <Namecheap's id>}. One query for all the
    # file's addresses
    addresses = {row.email.strip().lower() for row in rows}
    existing = session.exec(
        select(RecipientEmail).where(col(RecipientEmail.address).in_(addresses))
    ).all()
    owner_of = {(e.address, e.email_type.value): e.recipient_id for e in existing}

    # (address, type) -> the organization an earlier row (new or exists) put it
    # under. Error and skipped rows aren't added, since they won't be saved
    seen: dict[tuple[str, str], str] = {}
    checked = []
    for row in rows:
        name = clean_org_name(row.organization)
        key = name.lower()
        email = row.email.strip().lower()
        email_type = row.type.strip().lower()

        # the Config organization with this row's name (None: not in Config yet)
        org = by_name.get(key)
        # the Config organization that owns this email + type (None: nobody yet)
        owner_id = owner_of.get((email, email_type))
        # the organization an earlier row listed this email + type under
        # (None: first time in the file)
        first_listed_under = seen.get((email, email_type))

        # first match wins
        if row.row in skip:
            status, message = ImportRowStatus.skipped, None
        elif not name:
            status, message = ImportRowStatus.error, "Organization is empty"
        elif not _EMAIL.match(email):
            status, message = ImportRowStatus.error, "Not a valid email"
        elif email_type not in EMAIL_TYPES:
            status = ImportRowStatus.error
            message = f"Type must be one of: {', '.join(EMAIL_TYPES)}"
        elif owner_id is not None and (org is None or owner_id != org.id):
            # The email + type already belongs to an organization in Config, and
            # it isn't the one this row names. Two ways that happens:
            # - org is None: this row's organization isn't in Config yet, so the
            #   owner must be some other organization
            # - owner_id != org.id: this row's organization is in Config, but the
            #   email + type belongs to a different one
            # Only owner_id == org.id (already on this same organization) gets
            # past this check; it's the next one
            status = ImportRowStatus.error
            message = f"{names_by_id[owner_id]} already has this address ({email_type})"
        elif owner_id is not None:
            status, message = ImportRowStatus.exists, "Already in Config"
        elif first_listed_under is not None and first_listed_under.lower() != key:
            # an earlier row of the file put this email + type under another
            # organization
            status = ImportRowStatus.error
            message = f"Also listed under {first_listed_under} in this file"
        elif first_listed_under is not None:
            status, message = ImportRowStatus.exists, "Repeated in this file"
        else:
            status, message = ImportRowStatus.new, None

        if status in (ImportRowStatus.new, ImportRowStatus.exists):
            seen.setdefault((email, email_type), name)

        checked.append(
            CheckedEmailRow(
                row=row.row,
                organization=name,
                email=email,
                type=email_type,
                status=status,
                message=message,
                organization_exists=org is not None,
            )
        )
    return checked


def _check_domains(
    session: Session,
    rows: list[DomainRow],
    skip: Collection[int],
    by_name: dict[str, Recipient],
    created: set[str],
) -> list[CheckedDomainRow]:
    # the file's domains that are already in Config, and the links they have
    names = {extract_domain(row.domain) for row in rows} - {None}
    known_domains = set(
        session.exec(select(Domain.domain).where(col(Domain.domain).in_(names))).all()
    )
    links = session.exec(
        select(DomainRecipient, Domain, Recipient)
        .join(Domain, col(DomainRecipient.domain_id) == Domain.id)
        .join(Recipient, col(DomainRecipient.recipient_id) == Recipient.id)
        .where(col(Domain.domain).in_(names))
    ).all()
    existing_links = {(d.domain, r.id, link.relation.value) for link, d, r in links}
    # (domain, role) -> names of the organizations already in that role
    holders: dict[tuple[str, str], list[str]] = defaultdict(list)
    for link, d, r in links:
        holders[(d.domain, link.relation.value)].append(r.name)

    # links (domain, role, organization) an earlier new row already adds
    seen: set[tuple[str, str, str]] = set()
    checked = []
    for row in rows:
        domain = extract_domain(row.domain)
        role = row.role.strip().lower()
        name = clean_org_name(row.organization)
        key = name.lower()
        # the Config organization with this row's name (None: not in Config yet)
        org = by_name.get(key)

        # first match wins
        message = None
        if row.row in skip:
            status = ImportRowStatus.skipped
        elif domain is None:
            status, message = ImportRowStatus.error, "Not a valid domain"
        elif role not in ROLES:
            status = ImportRowStatus.error
            message = f"Role must be one of: {', '.join(ROLES)}"
        elif not name:
            status, message = ImportRowStatus.error, "Organization is empty"
        elif org is None and key not in created:
            # in neither Config nor a new Emails row
            status = ImportRowStatus.error
            message = (
                "Organization not found: it isn't in Config or in a new Emails row"
            )
        elif org is not None and (domain, org.id, role) in existing_links:
            # this exact link (domain + organization + role) is in Config
            status, message = ImportRowStatus.exists, "Already in Config"
        elif (domain, role, key) in seen:
            # an earlier row of the file adds this exact link
            status, message = ImportRowStatus.exists, "Repeated in this file"
        else:
            status = ImportRowStatus.new
            seen.add((domain, role, key))
            # a site can have several organizations in one role; say so
            others = [
                n for n in holders[(domain, role)] if normalise_org_name(n) != key
            ]
            if others:
                message = (
                    f"{domain} already has a {role.replace('_', ' ')} "
                    f"({', '.join(others)}); this one is added alongside"
                )

        checked.append(
            CheckedDomainRow(
                row=row.row,
                # a domain that couldn't be read is kept as typed, to fix it
                domain=domain or row.domain.strip(),
                role=role,
                organization=name,
                status=status,
                message=message,
                domain_exists=domain in known_domains,
                organization_exists=org is not None,
            )
        )
    return checked


# --- saving ---


def save_rows(*, session: Session, check: ImportCheck) -> ImportResult:
    """Add the check's "new" rows: organizations (created with their first new
    email), emails, domains and links. One commit for everything, so an error
    saves nothing. Run check_rows right before, in the same request, so the
    check matches the DB."""
    # organizations by normalised name: Config's, plus the ones created here
    by_name = {
        normalise_org_name(r.name): r for r in session.exec(select(Recipient)).all()
    }
    organizations_created = emails_added = links_added = 0
    # domains this import creates; several rows can link the same new domain
    new_domains: set[str] = set()

    def organization(name: str) -> Recipient:
        """The organization with this name, created if it's new."""
        nonlocal organizations_created
        key = normalise_org_name(name)
        if key not in by_name:
            # RecipientCreate cleans the name like the Config page does
            org = Recipient.model_validate(RecipientCreate(name=name))
            session.add(org)
            by_name[key] = org
            organizations_created += 1
        return by_name[key]

    for email_row in check.emails:
        if email_row.status != ImportRowStatus.new:
            continue
        org = organization(email_row.organization)
        session.add(
            RecipientEmail(
                recipient_id=org.id,
                address=email_row.email,
                email_type=EmailType(email_row.type),
            )
        )
        emails_added += 1

    for domain_row in check.domains:
        if domain_row.status != ImportRowStatus.new:
            continue
        if not domain_row.domain_exists:
            new_domains.add(domain_row.domain)
        # finds the domain, or creates it (no commit; saved with everything else)
        domain = get_or_create_domain(session=session, name=domain_row.domain)
        session.add(
            DomainRecipient(
                domain_id=domain.id,
                recipient_id=organization(domain_row.organization).id,
                relation=DomainRelation(domain_row.role),
            )
        )
        links_added += 1

    session.commit()
    return ImportResult(
        organizations_created=organizations_created,
        emails_added=emails_added,
        domains_created=len(new_domains),
        links_added=links_added,
    )
