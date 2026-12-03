"""Schemas for importing Config contacts from a spreadsheet. No tables: the rows
are saved as the usual Recipient, RecipientEmail, Domain and DomainRecipient.

The file has two tabs:
- Emails: organization | email | type (one row per email; an organization that
  isn't in Config yet is created with its first email)
- Domains: domain | role | organization (one row per link)

Values are kept as plain text (type and role too), so a wrong value shows up as
an error on that row instead of rejecting the whole file.
"""

from sqlmodel import SQLModel

from app.models.dmca.enums import ImportRowStatus


class EmailRow(SQLModel):
    # the row's number in the sheet (the header is row 1), to find it there and
    # to say which rows to skip
    row: int
    organization: str = ""
    email: str = ""
    # dmca / abuse / csam / general
    type: str = ""


class DomainRow(SQLModel):
    row: int
    domain: str = ""
    # website_owner / cdn / host / registrar
    role: str = ""
    organization: str = ""


# all the rows of one import, both tabs, as read from the file
class ImportRows(SQLModel):
    emails: list[EmailRow] = []
    domains: list[DomainRow] = []


class CheckedEmailRow(EmailRow):
    status: ImportRowStatus
    # why it's an error, or more about what happens ("Already in Config", ...)
    message: str | None = None
    # the organization is already in Config (else this import creates it)
    organization_exists: bool = False


class CheckedDomainRow(DomainRow):
    status: ImportRowStatus
    message: str | None = None
    # already in Config (else this import creates it)
    domain_exists: bool = False
    organization_exists: bool = False


# what saving would do with each row: the preview the admin sees
class ImportCheck(SQLModel):
    emails: list[CheckedEmailRow]
    domains: list[CheckedDomainRow]


# what saving added (rows that were "exists", "error" or "skipped" add nothing)
class ImportResult(SQLModel):
    organizations_created: int
    emails_added: int
    domains_created: int
    links_added: int
