"""Template-based channel drafts grounded in the saved company profile."""

from __future__ import annotations

from datetime import datetime

from marketmind.settings import workspace_file


def value(profile: dict, key: str, fallback: str) -> str:
    text = str(profile.get(key, "")).strip()
    return text or fallback


def sentence(text: str) -> str:
    text = text.strip()
    return text if not text or text[-1] in ".!?" else f"{text}."


def lower_first(text: str) -> str:
    return text[0].lower() + text[1:] if text and not text[:2].isupper() else text


def describe_product(brand: str, products: str, audience: str) -> str:
    """One sentence naming the product; the audience clause is skipped when the product description already states it."""
    audience_lead = " ".join(audience.lower().split()[:3])
    if audience_lead and audience_lead in products.lower():
        return sentence(f"{brand} is {products}")
    return sentence(f"{brand} is {products} for {lower_first(audience)}")


def build_drafts(knowledge: dict, campaign_goal: str, call_to_action: str) -> dict:
    profile = knowledge.get("company_profile", {})
    company = value(profile, "company_name", "Our company")
    brand = value(profile, "brand_name", value(profile, "products", "Our product"))
    products = value(profile, "products", brand)
    if products.startswith(("A ", "An ", "The ")):
        products = products[0].lower() + products[1:]
    audience = value(profile, "target_customer", "customers looking for a reliable solution")
    problem = value(profile, "customer_problem", "a common customer problem")
    usp = value(profile, "usp", "quality, reliability and professional support")
    tone = value(profile, "tone", "professional and trustworthy")
    location = value(profile, "location", "your area")
    restrictions = value(profile, "restrictions", "Verify all claims before publishing.")
    goal = campaign_goal.strip() or "Create awareness and invite a product consultation."
    cta = call_to_action.strip() or value(
        profile,
        "offer_price",
        "Contact us for a suitable recommendation.",
    )
    has_problem = bool(str(profile.get("customer_problem", "")).strip())
    hook = f"Sound familiar? {sentence(problem)}" if has_problem else f"Meet {brand}."
    intro = describe_product(brand, products, audience)
    benefit = sentence(usp)
    action = sentence(cta)
    hashtag = "".join(ch for ch in brand if ch.isalnum())

    common = {
        "company": company,
        "brand": brand,
        "product": products,
        "audience": audience,
        "problem": problem,
        "usp": usp,
        "location": location,
        "campaign_goal": goal,
        "call_to_action": cta,
        "tone": tone,
        "safety_note": restrictions,
    }

    location_line = f" Location: {location}." if location.lower() not in {"online", "not provided"} else ""
    drafts = {
        "instagram": {
            "format": "caption",
            "text": (
                f"{hook}\n\n"
                f"{intro}\n"
                f"{benefit}{location_line}\n\n"
                f"{action}\n\n"
                f"#{hashtag}"
            ),
            "visual_brief": (
                f"Create a clean product-focused advertising image for {brand}; "
                f"show the product in a realistic {location} setting, with no unsupported claims."
            ),
        },
        "facebook": {
            "format": "post",
            "text": (
                f"{intro}\n\n"
                f"{benefit}{location_line}\n\n"
                f"{action}\n\n"
                f"Learn more from {company}."
            ),
            "visual_brief": (
                f"Create a professional Facebook product graphic for {brand}, using brand-safe "
                f"colours and a clear consultation call-to-action."
            ),
        },
        "whatsapp": {
            "format": "short_message",
            "text": (
                f"Hello, we’d like to introduce {brand}.\n"
                f"{intro}\n"
                f"{benefit}\n\n"
                f"{action}\n"
                f"Reply if you’d like to know more."
            ),
            "visual_brief": "Use a simple product image with one verified benefit and one CTA.",
        },
        "email": {
            "format": "subject_and_body",
            "subject": f"A practical solution from {company}: {brand}",
            "text": (
                f"Hello,\n\n"
                f"{intro}\n"
                f"{benefit}{location_line}\n\n"
                f"{action}\n\n"
                f"Regards,\n{company}"
            ),
            "visual_brief": "Optional email banner using only approved product information.",
        },
    }

    source_refs = [
        "company_profile.company_name",
        "company_profile.brand_name",
        "company_profile.products",
        "company_profile.target_customer",
        "company_profile.customer_problem",
        "company_profile.usp",
        "company_profile.offer_price",
        "company_profile.restrictions",
    ]

    return {
        "schema_version": "drafts-1.0",
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "mode": "dry_run",
        "published": False,
        "source_knowledge_file": str(workspace_file("knowledge_base.json")),
        "campaign": common,
        "grounding": {
            "source_references": source_refs,
            "retrieval_method": "direct structured profile lookup",
            "human_review_required": True,
        },
        "drafts": drafts,
    }
