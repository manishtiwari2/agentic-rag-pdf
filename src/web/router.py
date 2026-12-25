"""Authenticated pages and the HTML fragments refreshed by htmx."""

from base64 import b64encode
import logging
from pathlib import Path
from uuid import UUID

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from ..api.auth import CSRF_COOKIE, SESSION_COOKIE, Identity
from ..api.errors import ApiError
from ..errors import PDFReadError
from ..generation.prompts import ABSTENTION_SENTENCE
from ..ingestion.highlight import render_highlight
from ..versioning import compare_versions

root = Path(__file__).resolve().parent
static_dir = root / "static"
templates = Jinja2Templates(directory=root / "templates")
router = APIRouter(include_in_schema=False)


def _account(request: Request) -> Identity | None:
    try:
        return request.app.state.accounts.authenticate(
            request.cookies.get(SESSION_COOKIE)
        )
    except ApiError as exc:
        if exc.status != 401:
            raise
        return None


def _page(request: Request, name: str, account: Identity | None = None, **context):
    return templates.TemplateResponse(
        request=request,
        name=name,
        context={
            "account": account,
            "csrf": request.cookies.get(CSRF_COOKIE, "") if account else "",
            **context,
        },
    )


def _sign_in(request: Request):
    if request.headers.get("HX-Request") == "true":
        return HTMLResponse(headers={"HX-Redirect": "/login"})
    return RedirectResponse("/login", status_code=303)


def _listing(request: Request, account: Identity) -> dict:
    """Documents, their file sizes and dates, and the versions to mark as newest."""
    library = request.app.state.library
    documents = library.list_documents(account.user_id)
    newest = {
        item.id
        for document in documents
        for item in document["versions"]
        if len(document["versions"]) > 1
        and all(
            (compare_versions(item.version, other.version) or 0) > 0
            for other in document["versions"]
            if other is not item
        )
    }
    return {
        "documents": documents,
        "files": library.version_files(account.user_id),
        "newest": newest,
    }


@router.get("/")
def index(request: Request):
    return RedirectResponse(
        "/library" if _account(request) else "/login", status_code=303
    )


@router.get("/login")
@router.get("/register")
def auth_page(request: Request):
    if _account(request):
        return RedirectResponse("/library", status_code=303)
    return _page(request, "auth.html", register=request.url.path == "/register")


@router.get("/library")
def library_page(request: Request):
    account = _account(request)
    if account is None:
        return _sign_in(request)
    state = request.app.state
    return _page(
        request,
        "library.html",
        account,
        active="library",
        **_listing(request, account),
        jobs=state.jobs.status(account.user_id),
        upload_limit=state.library.config.ingestion.max_upload_mb,
    )


@router.get("/fragments/documents")
def document_fragment(request: Request):
    account = _account(request)
    if account is None:
        return _sign_in(request)
    return _page(
        request,
        "documents.html",
        account,
        **_listing(request, account),
    )


@router.get("/fragments/uploads")
def job_fragment(request: Request):
    account = _account(request)
    if account is None:
        return _sign_in(request)
    return _page(
        request,
        "uploads.html",
        account,
        jobs=request.app.state.jobs.status(account.user_id),
    )


@router.get("/fragments/upload-targets")
def upload_targets(request: Request):
    account = _account(request)
    if account is None:
        return _sign_in(request)
    return _page(
        request,
        "upload_targets.html",
        account,
        documents=request.app.state.library.list_documents(account.user_id),
    )


@router.get("/fragments/sources")
def source_fragment(request: Request, selected: UUID | None = None):
    account = _account(request)
    if account is None:
        return _sign_in(request)
    return _page(
        request,
        "sources.html",
        account,
        selected=[selected] if selected else None,
        documents=request.app.state.library.list_documents(account.user_id),
    )


@router.get("/chat")
def chat_page(
    request: Request, chat_id: UUID | None = None, version: UUID | None = None
):
    account = _account(request)
    if account is None:
        return _sign_in(request)
    state = request.app.state
    documents = state.library.list_documents(account.user_id)
    if version is not None:
        state.library.require_versions(account.user_id, [version])
    messages = state.history.read(account.user_id, chat_id) if chat_id else []
    selected = (
        [version]
        if version
        else state.history.sources(account.user_id, chat_id)
        if chat_id
        else None
    )
    names = {
        str(item.id): document["name"]
        for document in documents
        for item in document["versions"]
    }
    return _page(
        request,
        "chat.html",
        account,
        active="chat",
        documents=documents,
        selected=selected,
        chats=state.history.list_chats(account.user_id),
        chat_id=chat_id,
        messages=messages,
        names=names,
        refusal=ABSTENTION_SENTENCE,
        max_question_chars=state.max_question_chars,
        upload_limit=state.library.config.ingestion.max_upload_mb,
    )


def _readable(passage: str) -> str:
    """Drop the pipe table marks that indexing adds, for display only."""
    lines = []
    for line in passage.splitlines():
        if line.startswith("|") and line.endswith("|"):
            cells = [cell.strip() for cell in line.strip("|").split("|")]
            if all(cell == "---" for cell in cells):
                continue
            line = " · ".join(cell for cell in cells if cell)
        lines.append(line)
    return "\n".join(lines)


def _cited_context(
    request: Request, account: Identity, version_id: UUID, chunk_id: str, number: int
) -> dict:
    source = request.app.state.library.citation_source(
        account.user_id, version_id, chunk_id, number
    )
    preview, highlighted = "", False
    try:
        png, highlighted = render_highlight(
            source.pdf, number, source.text, ocr=source.ocr
        )
        preview = b64encode(png).decode("ascii")
    except PDFReadError:
        logging.getLogger(__name__).warning(
            "Could not render cited PDF page %s", number
        )
    return {
        "source": source,
        "passage": _readable(source.text),
        "version_id": version_id,
        "chunk_id": chunk_id,
        "number": number,
        "preview": preview,
        "highlighted": highlighted,
    }


@router.get("/citations/{version_id}/{chunk_id}/pages/{number}", name="cited_page")
def cited_page(
    request: Request,
    version_id: UUID,
    chunk_id: str,
    number: int,
    chat_id: UUID | None = None,
):
    account = _account(request)
    if account is None:
        return _sign_in(request)
    return _page(
        request,
        "citation.html",
        account,
        chat_id=chat_id,
        **_cited_context(request, account, version_id, chunk_id, number),
    )


@router.get("/fragments/citations/{version_id}/{chunk_id}/pages/{number}")
def citation_fragment(request: Request, version_id: UUID, chunk_id: str, number: int):
    account = _account(request)
    if account is None:
        return _sign_in(request)
    return _page(
        request,
        "citation_body.html",
        account,
        **_cited_context(request, account, version_id, chunk_id, number),
        panel=True,
    )
