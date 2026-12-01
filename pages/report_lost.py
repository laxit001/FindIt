"""Report Lost Item page for FindIt."""

from components.navbar import render_page_header
from components.report_form import render_report_form

render_page_header(
    "Report Lost Item",
    "Provide clear details and a photo (if available) so FindIt's AI engine can search for matches.",
)
render_report_form("lost")
