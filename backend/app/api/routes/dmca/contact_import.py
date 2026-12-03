"""Config import: add organizations, emails and domain links from a .xlsx file.
Admin only. All paths start with /api/v1/dmca/import.

Both routes take the file plus the sheet row numbers the admin unticked
(skip_emails / skip_domains, as repeated form fields). Nothing is kept between
requests: the preview is worked out again on every call, and saving checks the
file again before writing.
"""

from typing import Annotated

from fastapi import APIRouter, Form, HTTPException, UploadFile
from sqlalchemy.exc import IntegrityError

from app.api.deps import AdminDep, SessionDep
from app.models.dmca.contact_import import ImportCheck, ImportResult, ImportRows
from app.services.contact_import import (
    ImportFileError,
    check_rows,
    read_workbook,
    save_rows,
)

router = APIRouter(prefix="/dmca/import", tags=["dmca"])

# the real sheet is ~20 KB; this only stops something huge
MAX_IMPORT_MB = 5
MAX_IMPORT_BYTES = MAX_IMPORT_MB * 1024 * 1024

# repeated form fields, e.g. skip_emails=3&skip_emails=12; empty when none
SkipRows = Annotated[list[int], Form()]


def read_upload(file: UploadFile) -> ImportRows:
    """The file's rows, or stop with a 413 (too big) or 422 (not a contacts
    sheet, with the reason)."""
    # read one byte past the limit, to know it's over without reading it all
    data = file.file.read(MAX_IMPORT_BYTES + 1)
    if len(data) > MAX_IMPORT_BYTES:
        raise HTTPException(
            status_code=413, detail=f"The file is over {MAX_IMPORT_MB} MB"
        )
    try:
        return read_workbook(data)
    except ImportFileError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e


@router.post("/preview", response_model=ImportCheck)
def preview_import(
    session: SessionDep,
    _: AdminDep,
    file: UploadFile,
    skip_emails: SkipRows = [],
    skip_domains: SkipRows = [],
) -> ImportCheck:
    """What importing the file would do with each row. Writes nothing."""
    rows = read_upload(file)
    return check_rows(
        session=session,
        rows=rows,
        skip_emails=set(skip_emails),
        skip_domains=set(skip_domains),
    )


@router.post("", response_model=ImportResult)
def run_import(
    session: SessionDep,
    _: AdminDep,
    file: UploadFile,
    skip_emails: SkipRows = [],
    skip_domains: SkipRows = [],
) -> ImportResult:
    """Add the file's new rows, leaving out the skipped ones. Rows with errors
    are left out too (the preview shows them). 409 if Config changed in a way
    that clashes since the check (e.g. someone added the same email meanwhile);
    nothing is saved then."""
    rows = read_upload(file)
    check = check_rows(
        session=session,
        rows=rows,
        skip_emails=set(skip_emails),
        skip_domains=set(skip_domains),
    )
    try:
        return save_rows(session=session, check=check)
    except IntegrityError as e:
        # a failed write leaves the session unusable until it's rolled back
        session.rollback()
        raise HTTPException(
            status_code=409,
            detail="Config changed while importing. Preview the file again.",
        ) from e
