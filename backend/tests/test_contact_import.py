"""Reading and checking a contacts import file (services/contact_import.py)."""

import io

import openpyxl
import pytest
from sqlmodel import Session, select

from app.crud.dmca.recipient import add_domain_recipient, add_email, create_recipient
from app.models.dmca import (
    DomainLinkCreate,
    DomainRelation,
    DomainRow,
    EmailRow,
    EmailType,
    ImportRows,
    ImportRowStatus,
    Recipient,
    RecipientCreate,
    RecipientEmailCreate,
)
from app.services.contact_import import ImportFileError, check_rows, read_workbook
from tests.conftest import auth_headers

NEW, EXISTS = ImportRowStatus.new, ImportRowStatus.exists
ERROR, SKIPPED = ImportRowStatus.error, ImportRowStatus.skipped


# --- helpers ---


def make_xlsx(tabs: dict[str, list[list]]) -> bytes:
    """An .xlsx file with one tab per entry: {tab name: rows, header first}."""
    workbook = openpyxl.Workbook()
    workbook.remove(workbook.active)
    for title, rows in tabs.items():
        sheet = workbook.create_sheet(title)
        for row in rows:
            sheet.append(row)
    out = io.BytesIO()
    workbook.save(out)
    return out.getvalue()


def make_org(
    session: Session, name: str, emails: list[tuple[str, EmailType]] = []
) -> Recipient:
    org = create_recipient(session=session, recipient_in=RecipientCreate(name=name))
    for address, email_type in emails:
        add_email(
            session=session,
            recipient_id=org.id,
            email_in=RecipientEmailCreate(address=address, email_type=email_type),
        )
    return org


def link(session: Session, org: Recipient, domain: str, role: DomainRelation) -> None:
    add_domain_recipient(
        session=session,
        recipient_id=org.id,
        link_in=DomainLinkCreate(domain=domain, relation=role),
    )


def email_rows(*rows: tuple[str, str, str]) -> list[EmailRow]:
    """Emails rows numbered like a sheet: 2, 3, 4, ..."""
    return [
        EmailRow(row=i, organization=o, email=e, type=t)
        for i, (o, e, t) in enumerate(rows, start=2)
    ]


def domain_rows(*rows: tuple[str, str, str]) -> list[DomainRow]:
    return [
        DomainRow(row=i, domain=d, role=r, organization=o)
        for i, (d, r, o) in enumerate(rows, start=2)
    ]


def check_emails(session: Session, *rows: tuple[str, str, str], skip=()):
    return check_rows(
        session=session, rows=ImportRows(emails=email_rows(*rows)), skip_emails=skip
    ).emails


def check_domains(
    session: Session, *rows: tuple[str, str, str], emails=(), skip_emails=(), skip=()
):
    return check_rows(
        session=session,
        rows=ImportRows(emails=email_rows(*emails), domains=domain_rows(*rows)),
        skip_emails=skip_emails,
        skip_domains=skip,
    ).domains


# --- reading the file ---


def test_read_workbook_reads_both_tabs_and_ignores_the_rest():
    data = make_xlsx(
        {
            "Emails": [
                # any column order and case; extra columns are ignored
                ["Email", "ORGANIZATION", "type", "extra"],
                ["abuse@namecheap.com", "Namecheap", "abuse", "x"],
                [None, None, None, None],  # empty rows are skipped
                ["csam@namecheap.com", "Namecheap", "csam", None],
            ],
            "Domains": [
                ["domain", "role", "organization"],
                ["hotpic.cc", "registrar", "Namecheap"],
            ],
            "Notes": [["anything"], ["at all"]],
        }
    )
    rows = read_workbook(data)
    # row numbers are the sheet's, so the skipped empty row 3 leaves a gap
    assert rows.emails == [
        EmailRow(
            row=2, organization="Namecheap", email="abuse@namecheap.com", type="abuse"
        ),
        EmailRow(
            row=4, organization="Namecheap", email="csam@namecheap.com", type="csam"
        ),
    ]
    assert rows.domains == [
        DomainRow(row=2, domain="hotpic.cc", role="registrar", organization="Namecheap")
    ]


def test_read_workbook_needs_both_tabs():
    data = make_xlsx({"Emails": [["organization", "email", "type"]]})
    with pytest.raises(ImportFileError, match="Emails tab and a Domains tab"):
        read_workbook(data)


def test_read_workbook_names_missing_columns():
    data = make_xlsx(
        {
            "Emails": [["organization", "email", "type"]],
            "Domains": [["domain", "organization"]],
        }
    )
    with pytest.raises(
        ImportFileError, match="Domains tab is missing these columns: role"
    ):
        read_workbook(data)


def test_read_workbook_rejects_a_non_xlsx_file():
    with pytest.raises(ImportFileError, match="isn't a .xlsx file"):
        read_workbook(b"organization,email,type\n")


# --- checking email rows ---


def test_new_organization_and_email(session: Session):
    [row] = check_emails(session, ("  Name   Cheap ", " Abuse@Namecheap.com ", "Abuse"))
    assert (row.status, row.organization_exists) == (NEW, False)
    # cleaned up for the preview
    assert (row.organization, row.email, row.type) == (
        "Name Cheap",
        "abuse@namecheap.com",
        "abuse",
    )


def test_new_email_on_existing_organization(session: Session):
    make_org(session, "Namecheap", [("abuse@namecheap.com", EmailType.abuse)])
    [row] = check_emails(session, ("NAMECHEAP", "csam@namecheap.com", "csam"))
    assert (row.status, row.organization_exists) == (NEW, True)


def test_email_already_on_the_organization(session: Session):
    make_org(session, "Namecheap", [("abuse@namecheap.com", EmailType.abuse)])
    [row] = check_emails(session, ("Namecheap", "abuse@namecheap.com", "abuse"))
    assert (row.status, row.message) == (EXISTS, "Already in Config")


def test_same_address_with_another_type_is_new(session: Session):
    make_org(session, "Namecheap", [("abuse@namecheap.com", EmailType.abuse)])
    [row] = check_emails(session, ("Namecheap", "abuse@namecheap.com", "general"))
    assert row.status == NEW


@pytest.mark.parametrize("organization", ["GoDaddy", "NewHost"])
def test_email_owned_by_another_organization(session: Session, organization: str):
    # GoDaddy is in Config, NewHost isn't: an error either way
    make_org(session, "Namecheap", [("abuse@namecheap.com", EmailType.abuse)])
    make_org(session, "GoDaddy")
    [row] = check_emails(session, (organization, "abuse@namecheap.com", "abuse"))
    assert (row.status, row.message) == (
        ERROR,
        "Namecheap already has this address (abuse)",
    )


@pytest.mark.parametrize(
    "row, message",
    [
        (("", "a@a.com", "dmca"), "Organization is empty"),
        (("A", "not-an-email", "dmca"), "Not a valid email"),
        (("A", "a@a.com", "dmcaa"), "Type must be one of: dmca, abuse, csam, general"),
    ],
)
def test_invalid_email_rows(session: Session, row, message: str):
    [checked] = check_emails(session, row)
    assert (checked.status, checked.message) == (ERROR, message)


def test_valid_emails_are_not_overchecked(session: Session):
    rows = check_emails(
        session,
        ("Cloudflare", "registrar-abuse@cloudflare.com", "abuse"),
        ("WhatsApp", "grievance_officer_wa@support.whatsapp.com", "general"),
        ("Shinjiru", "abuse@shinjiru.com.my", "abuse"),
    )
    assert [r.status for r in rows] == [NEW, NEW, NEW]


def test_row_repeated_in_the_file(session: Session):
    first, second = check_emails(
        session,
        ("Namecheap", "abuse@namecheap.com", "abuse"),
        ("namecheap", "abuse@namecheap.com", "abuse"),
    )
    assert first.status == NEW
    assert (second.status, second.message) == (EXISTS, "Repeated in this file")


def test_same_email_under_two_organizations_in_the_file(session: Session):
    first, second = check_emails(
        session,
        ("Namecheap", "abuse@namecheap.com", "abuse"),
        ("GoDaddy", "abuse@namecheap.com", "abuse"),
    )
    assert first.status == NEW
    assert (second.status, second.message) == (
        ERROR,
        "Also listed under Namecheap in this file",
    )


def test_row_numbers_are_kept(session: Session):
    rows = check_emails(session, ("A", "a@a.com", "dmca"), ("B", "b@b.com", "dmca"))
    assert [r.row for r in rows] == [2, 3]


# --- skipping email rows ---


def test_skipped_email_row(session: Session):
    first, second = check_emails(
        session, ("A", "a@a.com", "dmca"), ("B", "b@b.com", "dmca"), skip={2}
    )
    assert (first.status, second.status) == (SKIPPED, NEW)


def test_skipping_the_first_of_two_repeated_rows_makes_the_second_new(session: Session):
    first, second = check_emails(
        session,
        ("Namecheap", "abuse@namecheap.com", "abuse"),
        ("Namecheap", "abuse@namecheap.com", "abuse"),
        skip={2},
    )
    assert (first.status, second.status) == (SKIPPED, NEW)


def test_skipping_a_clashing_row_clears_the_clash(session: Session):
    first, second = check_emails(
        session,
        ("Namecheap", "abuse@namecheap.com", "abuse"),
        ("GoDaddy", "abuse@namecheap.com", "abuse"),
        skip={2},
    )
    assert (first.status, second.status) == (SKIPPED, NEW)


def test_an_error_row_does_not_clash_with_later_rows(session: Session):
    # row 2 is an error (no organization), so row 3 is the first real one
    first, second = check_emails(
        session, ("", "a@a.com", "dmca"), ("A", "a@a.com", "dmca")
    )
    assert (first.status, second.status) == (ERROR, NEW)


# --- checking domain rows ---


def test_domain_for_an_organization_new_in_the_file(session: Session):
    [row] = check_domains(
        session,
        ("hotpic.cc", "registrar", "namecheap"),
        emails=[("Namecheap", "abuse@namecheap.com", "abuse")],
    )
    assert (row.status, row.domain_exists, row.organization_exists) == (
        NEW,
        False,
        False,
    )


def test_domain_for_an_existing_organization(session: Session):
    make_org(session, "Namecheap")
    [row] = check_domains(session, ("hotpic.cc", "registrar", "Namecheap"))
    assert (row.status, row.organization_exists) == (NEW, True)


def test_existing_domain_gets_a_new_link(session: Session):
    org = make_org(session, "Cloudflare")
    link(session, org, "hotpic.cc", DomainRelation.cdn)
    [row] = check_domains(session, ("hotpic.cc", "registrar", "Cloudflare"))
    assert (row.status, row.message, row.domain_exists) == (NEW, None, True)


def test_domain_for_an_unknown_organization(session: Session):
    [row] = check_domains(session, ("hotpic.cc", "registrar", "Namecheap"))
    assert row.status == ERROR
    assert row.message == (
        "Organization not found: it isn't in Config or in a new Emails row"
    )


def test_domain_for_an_organization_whose_email_row_is_skipped(session: Session):
    [row] = check_domains(
        session,
        ("hotpic.cc", "host", "Sollutium"),
        emails=[("Sollutium", "abuse@sollutium.com", "abuse")],
        skip_emails={2},
    )
    assert row.status == ERROR


def test_domain_for_an_organization_whose_email_row_is_an_error(session: Session):
    [row] = check_domains(
        session,
        ("hotpic.cc", "host", "Sollutium"),
        emails=[("Sollutium", "not-an-email", "abuse")],
    )
    assert row.status == ERROR


def test_domain_is_read_like_a_pasted_link(session: Session):
    make_org(session, "Namecheap")
    [row] = check_domains(
        session, ("https://www.HotPic.cc/some/page", " Registrar ", "Namecheap")
    )
    assert (row.status, row.domain, row.role) == (NEW, "hotpic.cc", "registrar")


@pytest.mark.parametrize(
    "row, message",
    [
        (("not a domain", "host", "Namecheap"), "Not a valid domain"),
        (
            ("hotpic.cc", "owner", "Namecheap"),
            "Role must be one of: website_owner, cdn, host, registrar",
        ),
        (("hotpic.cc", "host", ""), "Organization is empty"),
    ],
)
def test_invalid_domain_rows(session: Session, row, message: str):
    make_org(session, "Namecheap")
    [checked] = check_domains(session, row)
    assert (checked.status, checked.message) == (ERROR, message)


def test_invalid_domain_is_kept_as_typed(session: Session):
    make_org(session, "Namecheap")
    [row] = check_domains(session, (" not a domain ", "host", "Namecheap"))
    assert row.domain == "not a domain"


def test_link_already_in_config(session: Session):
    org = make_org(session, "Namecheap")
    link(session, org, "hotpic.cc", DomainRelation.registrar)
    [row] = check_domains(session, ("hotpic.cc", "registrar", "namecheap"))
    assert (row.status, row.message) == (EXISTS, "Already in Config")


def test_another_organization_in_the_same_role_is_added_alongside(session: Session):
    make_org(session, "Sollutium")
    old_host = make_org(session, "OldHost")
    link(session, old_host, "hotpic.cc", DomainRelation.host)
    [row] = check_domains(session, ("hotpic.cc", "host", "Sollutium"))
    assert row.status == NEW
    assert row.message == (
        "hotpic.cc already has a host (OldHost); this one is added alongside"
    )


def test_domain_row_repeated_in_the_file(session: Session):
    make_org(session, "Namecheap")
    first, second = check_domains(
        session,
        ("hotpic.cc", "registrar", "Namecheap"),
        ("www.hotpic.cc", "registrar", "NAMECHEAP"),
    )
    assert first.status == NEW
    assert (second.status, second.message) == (EXISTS, "Repeated in this file")


def test_skipped_domain_row(session: Session):
    make_org(session, "Namecheap")
    first, second = check_domains(
        session,
        ("hotpic.cc", "registrar", "Namecheap"),
        ("hotpic.cc", "registrar", "Namecheap"),
        skip={2},
    )
    # skipping the first makes the repeat the one that's added
    assert (first.status, second.status) == (SKIPPED, NEW)


def test_check_writes_nothing(session: Session):
    check_rows(
        session=session,
        rows=ImportRows(
            emails=email_rows(("Namecheap", "abuse@namecheap.com", "abuse")),
            domains=domain_rows(("hotpic.cc", "registrar", "Namecheap")),
        ),
    )
    session.rollback()
    assert session.exec(select(Recipient)).all() == []


# --- routes: preview and import ---

URL = "/api/v1/dmca/import"


def upload(client, url, headers, data: bytes, skip_emails=(), skip_domains=()):
    return client.post(
        url,
        headers=headers,
        files={"file": ("contacts.xlsx", data)},
        data={"skip_emails": list(skip_emails), "skip_domains": list(skip_domains)},
    )


def contacts_file(emails: list[list], domains: list[list]) -> bytes:
    return make_xlsx(
        {
            "Emails": [["organization", "email", "type"], *emails],
            "Domains": [["domain", "role", "organization"], *domains],
        }
    )


SHEET = contacts_file(
    emails=[
        ["Namecheap", "abuse@namecheap.com", "abuse"],  # row 2
        ["Namecheap", "csam@namecheap.com", "csam"],  # row 3
        ["Sollutium", "abuse@sollutium.com", "abuse"],  # row 4
        ["Broken", "not-an-email", "abuse"],  # row 5: error
    ],
    domains=[
        ["hotpic.cc", "registrar", "Namecheap"],  # row 2
        ["hotpic.cc", "host", "Sollutium"],  # row 3
        ["dropgalaxy.com", "registrar", "namecheap"],  # row 4
        ["broken.com", "host", "Broken"],  # row 5: error (its org isn't added)
    ],
)


@pytest.fixture
def admin(admin_token) -> dict[str, str]:
    return auth_headers(admin_token)


def test_member_cannot_preview_or_import(client, member_token):
    member = auth_headers(member_token)
    assert upload(client, f"{URL}/preview", member, SHEET).status_code == 403
    assert upload(client, URL, member, SHEET).status_code == 403


def test_preview_shows_each_row_and_writes_nothing(client, session: Session, admin):
    response = upload(client, f"{URL}/preview", admin, SHEET)
    assert response.status_code == 200, response.text
    body = response.json()
    assert [r["status"] for r in body["emails"]] == ["new", "new", "new", "error"]
    assert [r["status"] for r in body["domains"]] == ["new", "new", "new", "error"]
    assert body["emails"][0]["row"] == 2
    assert session.exec(select(Recipient)).all() == []


def test_preview_of_a_bad_file_is_422_with_the_reason(client, admin):
    response = upload(client, f"{URL}/preview", admin, b"not a spreadsheet")
    assert response.status_code == 422
    assert response.json()["detail"] == "This isn't a .xlsx file"


def test_import_adds_the_new_rows(client, session: Session, admin):
    response = upload(client, URL, admin, SHEET)
    assert response.status_code == 200, response.text
    # the error rows (Broken) are left out
    assert response.json() == {
        "organizations_created": 2,
        "emails_added": 3,
        "domains_created": 2,
        "links_added": 3,
    }
    names = sorted(r.name for r in session.exec(select(Recipient)).all())
    assert names == ["Namecheap", "Sollutium"]

    resolved = client.get(
        "/api/v1/dmca/domains/resolve?domains=hotpic.cc", headers=admin
    ).json()
    links = {
        (link["relation"], link["recipient"]["name"])
        for link in resolved[0]["recipient_links"]
    }
    assert links == {("registrar", "Namecheap"), ("host", "Sollutium")}


def test_importing_the_same_file_again_adds_nothing(client, admin):
    upload(client, URL, admin, SHEET)
    preview = upload(client, f"{URL}/preview", admin, SHEET).json()
    assert [r["status"] for r in preview["emails"]] == [
        "exists",
        "exists",
        "exists",
        "error",
    ]
    assert [r["status"] for r in preview["domains"]] == [
        "exists",
        "exists",
        "exists",
        "error",
    ]
    assert upload(client, URL, admin, SHEET).json() == {
        "organizations_created": 0,
        "emails_added": 0,
        "domains_created": 0,
        "links_added": 0,
    }


def test_import_matches_existing_organizations_by_name(client, session: Session, admin):
    make_org(session, "NAMECHEAP")
    result = upload(client, URL, admin, SHEET).json()
    # only Sollutium is new; Namecheap's rows go to the existing NAMECHEAP
    assert result["organizations_created"] == 1
    names = sorted(r.name for r in session.exec(select(Recipient)).all())
    assert names == ["NAMECHEAP", "Sollutium"]


def test_skipped_rows_are_not_imported(client, session: Session, admin):
    # skip Sollutium's only email (row 4): its host link (row 3) can't be added
    preview = upload(client, f"{URL}/preview", admin, SHEET, skip_emails=[4]).json()
    assert preview["emails"][2]["status"] == "skipped"
    assert preview["domains"][1]["status"] == "error"

    result = upload(client, URL, admin, SHEET, skip_emails=[4], skip_domains=[4]).json()
    assert result == {
        "organizations_created": 1,
        "emails_added": 2,
        "domains_created": 1,
        "links_added": 1,
    }
    assert [r.name for r in session.exec(select(Recipient)).all()] == ["Namecheap"]
