"""JSON-LD for role pages: FAQPage and SoftwareApplication. Built only from stored page text."""

from __future__ import annotations

from typing import Any

from apps.seo.models import RolePage

APP_NAME = "ResumeIntel AI"


def role_page_jsonld(page: RolePage) -> list[dict[str, Any]]:
    faq = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {
                "@type": "Question",
                "name": item["question"],
                "acceptedAnswer": {"@type": "Answer", "text": item["answer"]},
            }
            for item in page.faq
        ],
    }
    app = {
        "@context": "https://schema.org",
        "@type": "SoftwareApplication",
        "name": f"{APP_NAME} resume checker for {page.role_name}",
        "applicationCategory": "BusinessApplication",
        "operatingSystem": "Web",
    }
    return [faq, app]
