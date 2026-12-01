"""Report Found Item page for FindIt."""

from components.navbar import render_page_header
from components.report_form import render_report_form

render_page_header(
    "Report Found Item",
    "Log an item you discovered so its owner can be notified and reunited with it.",
)
render_report_form("found")
