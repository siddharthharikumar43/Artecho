import csv
import datetime
import json
import math
import re
import statistics


# ==============================================================================
# CRAFT HERITAGE KNOWLEDGE BASE & REGIONAL PRICING BENCHMARKS
# ==============================================================================

CRAFT_PROFILES = {
    "handloom": {
        "origin_region": "Balaramapuram & Chendamangalam, Kerala",
        "heritage_tag": "Traditional Hand-Spun & Pit-Loom Weaving",
        "base_hourly_rate": 250,
        "material_multiplier": 1.35,
        "keywords": ["saree", "kasavu", "cotton", "silk", "weave", "loom", "fabric", "shawl", "mundu"],
        "story_en": "Woven thread by thread on traditional wooden pit-looms, preserving centuries-old regional textile motifs.",
        "tagline_ml": "പരമ്പരാഗത കൈത്തറി നെയ്ത്തിന്റെ തനിമയും കരവിരുതും.",
        "tagline_hi": "पारंपरिक हथकरघा बुनाई की विरासत और कारीगरों की कला।",
    },
    "woodcraft": {
        "origin_region": "Malabar & Travancore Artisan Clusters",
        "heritage_tag": "Hand-Carved Rosewood & Sustainable Timber",
        "base_hourly_rate": 290,
        "material_multiplier": 1.45,
        "keywords": ["wood", "carving", "nettipattam", "elephant", "box", "sculpture", "teak", "rosewood"],
        "story_en": "Hand-chiseled from sustainably sourced timber using generations-old joinery and natural beeswax finishes.",
        "tagline_ml": "പ്രകൃതിദത്ത തടിയിൽ കൊത്തിയെടുത്ത പരമ്പരാഗത ശില്പകല.",
        "tagline_hi": "प्राकृतिक लकड़ी पर बारीक नक्काशी और पारंपरिक शिल्प।",
    },
    "metalwork": {
        "origin_region": "Aranmula & Mannar Craft Clusters",
        "heritage_tag": "Bell-Metal & Speculum Alloy Casting",
        "base_hourly_rate": 330,
        "material_multiplier": 1.60,
        "keywords": ["brass", "bronze", "lamp", "nilavilakku", "mirror", "aranmula", "metal", "bell"],
        "story_en": "Cast using lost-wax metallurgy and hand-polished to a mirror luster by master metal-smiths.",
        "tagline_ml": "പരമ്പരാഗത ലോഹനിർമ്മാണ വൈദഗ്ധ്യത്തിന്റെ തിളക്കം.",
        "tagline_hi": "पारंपरिक धातु ढलाई और हस्तनिर्मित कारीगरी।",
    },
    "pottery": {
        "origin_region": "Palakkad & Thrissur Terracotta Guilds",
        "heritage_tag": "Wheel-Thrown & Wood-Fired Terracotta",
        "base_hourly_rate": 220,
        "material_multiplier": 1.25,
        "keywords": ["clay", "pot", "terracotta", "ceramic", "vase", "mug", "bowl", "earthen"],
        "story_en": "Shaped from river-bed clay on a kick-wheel and wood-kiln fired for breathable, earthy durability.",
        "tagline_ml": "കളിമണ്ണിൽ തീർത്ത പരിസ്ഥിതി സൗഹൃദ കരകൗശല നിർമ്മിതി.",
        "tagline_hi": "शुद्ध मिट्टी से निर्मित पारंपरिक टेराकोटा कला।",
    },
    "coir_bamboo": {
        "origin_region": "Alappuzha & Wayanad Eco-Clusters",
        "heritage_tag": "Natural Fiber & Woven Bamboo Craft",
        "base_hourly_rate": 210,
        "material_multiplier": 1.20,
        "keywords": ["coir", "bamboo", "mat", "basket", "jute", "rattan", "cane", "eco"],
        "story_en": "Hand-braided from renewable natural fibers, combining zero-waste sustainability with everyday utility.",
        "tagline_ml": "പ്രകൃതിദത്ത നാരുകളിൽ നെയ്തെടുത്ത സുസ്ഥിര കരകൗശലം.",
        "tagline_hi": "प्राकृतिक रेशों और बांस से बनी पर्यावरण-अनुकूल कलाकृति।",
    },
}

DEMAND_SEASONS = {
    "standard": {"label": "Standard Year-Round Retail", "multiplier": 1.00},
    "festival": {"label": "Festival / Onam & Diwali Gifting Peak", "multiplier": 1.15},
    "export": {"label": "International Curated Exhibition", "multiplier": 1.30},
}


# ==============================================================================
# MODULE 1: VOICEWEAVER (Spoken Transcript NLP & Entity Extraction)
# ==============================================================================

class VoiceWeaver:
    """Parses unstructured voice-to-text artisan notes into structured product fields."""

    @staticmethod
    def parse_transcript(transcript):
        text = transcript.strip()
        lower = text.lower()

        # 1. Detect craft category via weighted keyword scoring
        detected_category = "handloom"
        best_hits = 0
        matched_keywords = []
        for cat, info in CRAFT_PROFILES.items():
            hits = [kw for kw in info["keywords"] if kw in lower]
            if len(hits) > best_hits:
                best_hits = len(hits)
                detected_category = cat
                matched_keywords = hits

        # 2. Extract labor duration ("12 hours", "2.5 days")
        hours_spent = 8.0
        hour_match = re.search(r"(\d+(?:\.\d+)?)\s*(?:hour|hours|hr|hrs)", lower)
        day_match = re.search(r"(\d+(?:\.\d+)?)\s*(?:day|days)", lower)
        if hour_match:
            hours_spent = float(hour_match.group(1))
        elif day_match:
            hours_spent = float(day_match.group(1)) * 6.5

        # 3. Extract raw material expenditure ("650 rupees", "rs. 1200")
        material_cost = 450.0
        cost_match = re.search(
            r"(?:rs\.?|rupees|inr)\s*(\d+(?:\.\d+)?)|(\d+(?:\.\d+)?)\s*(?:rs\.?|rupees|inr)",
            lower,
        )
        if cost_match:
            raw_num = cost_match.group(1) or cost_match.group(2)
            material_cost = float(raw_num)

        # 4. Extract physical dimensions ("14x10 inches", "30 x 20 cm")
        dim_match = re.search(r"(\d+(?:\.\d+)?\s*x\s*\d+(?:\.\d+)?(?:\s*x\s*\d+(?:\.\d+)?)?\s*(?:cm|mm|inch|inches|in|ft)?)", lower)
        dimensions = dim_match.group(1) if dim_match else "Standard Artisan Sizing"

        # 5. Extract batch quantity if mentioned ("5 pieces", "batch of 10")
        qty_match = re.search(r"(?:batch of\s*)?(\d+)\s*(?:piece|pieces|pcs|units|items)", lower)
        batch_qty = int(qty_match.group(1)) if qty_match else 1

        confidence = round(min(0.98, 0.60 + (best_hits * 0.12)), 2)

        return {
            "raw_transcript": text,
            "inferred_category": detected_category,
            "matched_keywords": matched_keywords,
            "estimated_hours": hours_spent,
            "material_cost_inr": material_cost,
            "dimensions": dimensions,
            "batch_quantity": batch_qty,
            "confidence": confidence,
        }


# ==============================================================================
# MODULE 2: CRAFTLENS (Visual Attribute Cataloging & Provenance Passport)
# ==============================================================================

class CraftLens:
    """Builds digital provenance metadata, SKU codes, and quality indices."""

    @staticmethod
    def build_provenance_record(title, category, colors_raw, finish_type, motif_style, eco_certified):
        profile = CRAFT_PROFILES.get(category, CRAFT_PROFILES["handloom"])
        palette = [c.strip().title() for c in colors_raw.split(",") if c.strip()] or ["Natural Earth", "Warm Ivory"]

        # Calculate Provenance & Craftsmanship Authenticity Index (0-100)
        score = 74
        if finish_type in ("hand-finished", "natural-dye", "raw-organic"):
            score += 12
        if eco_certified == "yes":
            score += 8
        if len(motif_style.strip()) >= 5:
            score += 5
        authenticity_index = min(99, score)

        sku = f"AE-{category[:3].upper()}-{datetime.datetime.now().strftime('%m%d%H%M%S')}"

        return {
            "sku": sku,
            "title": title.strip().title(),
            "category": category,
            "heritage_tag": profile["heritage_tag"],
            "origin_region": profile["origin_region"],
            "color_palette": palette,
            "finish_type": finish_type,
            "motif_style": motif_style.strip().capitalize(),
            "eco_certified": (eco_certified == "yes"),
            "authenticity_index": authenticity_index,
        }


# ==============================================================================
# MODULE 3: ECHOWEAVE (Fair-Trade Pricing, Impact Modeling & Multilingual Copy)
# ==============================================================================

class EchoWeave:
    """Generates fair-trade pricing tiers, middleman comparisons, and multilingual listings."""

    @staticmethod
    def model_pricing(category, material_cost, labor_hours, complexity_tier, season_key):
        profile = CRAFT_PROFILES.get(category, CRAFT_PROFILES["handloom"])
        complexity_mult = {"standard": 1.0, "intricate": 1.25, "masterpiece": 1.55}.get(complexity_tier, 1.0)
        season_info = DEMAND_SEASONS.get(season_key, DEMAND_SEASONS["standard"])

        direct_material = material_cost * profile["material_multiplier"]
        artisan_wage = labor_hours * profile["base_hourly_rate"] * complexity_mult
        packaging_logistics = (direct_material + artisan_wage) * 0.10
        platform_fee = (direct_material + artisan_wage) * 0.05  # Low 5% cooperative fee

        base_total = (direct_material + artisan_wage + packaging_logistics + platform_fee) * season_info["multiplier"]
        d2c_price = math.ceil(base_total / 50.0) * 50
        boutique_price = math.ceil((d2c_price * 1.25) / 50.0) * 50

        # Compare ArtEcho direct payout vs. traditional multi-tier middleman channel (~34% of retail)
        artecho_artisan_payout = round(direct_material + artisan_wage, 2)
        artecho_share_pct = round((artecho_artisan_payout / d2c_price) * 100, 1)
        traditional_middleman_payout = round(d2c_price * 0.34, 2)
        net_artisan_uplift = round(artecho_artisan_payout - traditional_middleman_payout, 2)

        return {
            "season_label": season_info["label"],
            "material_allowance_inr": round(direct_material, 2),
            "artisan_labor_inr": round(artisan_wage, 2),
            "packaging_and_fee_inr": round(packaging_logistics + platform_fee, 2),
            "recommended_d2c_inr": d2c_price,
            "boutique_export_inr": boutique_price,
            "artecho_artisan_payout_inr": artecho_artisan_payout,
            "artecho_share_pct": artecho_share_pct,
            "traditional_payout_inr": traditional_middleman_payout,
            "net_uplift_inr": net_artisan_uplift,
        }

    @staticmethod
    def compose_multilingual_listing(artisan_name, lens_data, voice_data, pricing_data):
        profile = CRAFT_PROFILES.get(lens_data["category"], CRAFT_PROFILES["handloom"])
        palette_str = ", ".join(lens_data["color_palette"])
        eco_note = " Crafted with verified eco-friendly materials." if lens_data["eco_certified"] else ""

        story_en = (
            f"Handcrafted by {artisan_name} in {lens_data['origin_region']}, this "
            f"{lens_data['title']} highlights {lens_data['motif_style'].lower()} artistry in "
            f"{palette_str}. {profile['story_en']} Each piece takes ~{voice_data['estimated_hours']:.1f} hours "
            f"to complete with a {lens_data['finish_type']} finish.{eco_note}"
        )

        seo_tags = [
            f"#{lens_data['category']}",
            "#ArtEchoVerified",
            "#HandmadeInIndia",
            f"#{lens_data['motif_style'].replace(' ', '')}",
            "#FairTradeArtisan",
            "#VocalForLocal",
        ]

        return {
            "headline": f"{lens_data['title']} | {lens_data['heritage_tag']}",
            "description_en": story_en,
            "tagline_ml": profile["tagline_ml"],
            "tagline_hi": profile["tagline_hi"],
            "dimensions": voice_data["dimensions"],
            "batch_quantity": voice_data["batch_quantity"],
            "seo_tags": seo_tags,
            "pricing": pricing_data,
        }


# ==============================================================================
# CLI WORKFLOW, ANALYTICS DASHBOARD & EXPORT SUITE
# ==============================================================================

def prompt_choice(prompt, options):
    opts = "/".join(options)
    while True:
        val = input(f"{prompt} ({opts}): ").strip().lower()
        if val in options:
            return val
        print(f"  [!] Invalid choice. Enter one of: {opts}")


def prompt_float(prompt, default_val):
    raw = input(f"{prompt} [default {default_val}]: ").strip()
    if not raw:
        return float(default_val)
    try:
        num = float(raw)
        return num if num > 0 else float(default_val)
    except ValueError:
        return float(default_val)


def onboard_product(catalog):
    print("\n--- Step 1: VoiceWeaver Audio/Text Onboarding ---")
    artisan = input("Artisan / Guild Name: ").strip() or "Kerala Heritage Guild"
    print("Enter spoken craft notes (mention item, material cost, hours, size, or batch):")
    print("  Sample: 'Handwoven kasavu cotton saree with temple border, 14 hours work, 650 rupees yarn, 2 pieces'")
    transcript = input("> ").strip() or "Handcrafted traditional piece taking 10 hours with 500 rupees material."

    voice_data = VoiceWeaver.parse_transcript(transcript)
    print(f"\n  [VoiceWeaver] Category: '{voice_data['inferred_category']}' "
          f"(Confidence: {int(voice_data['confidence'] * 100)}%, Matched: {voice_data['matched_keywords'] or ['default']})")

    if prompt_choice("Keep detected category?", ["yes", "no"]) == "no":
        category = prompt_choice("Select category", list(CRAFT_PROFILES.keys()))
    else:
        category = voice_data["inferred_category"]

    print("\n--- Step 2: CraftLens Visual & Provenance Tagging ---")
    title = input("Product Title: ").strip() or f"Artisan {category.title()} Edition"
    colors = input("Color Palette (comma-separated, e.g., Cream, Antique Gold): ").strip()
    finish = prompt_choice("Finish Type", ["hand-finished", "natural-dye", "raw-organic", "polished"])
    motif = input("Motif / Pattern Style: ").strip() or "Classic Regional Motif"
    eco = prompt_choice("Uses certified natural/zero-waste materials?", ["yes", "no"])

    lens_data = CraftLens.build_provenance_record(title, category, colors, finish, motif, eco)

    print("\n--- Step 3: EchoWeave Fair-Trade Pricing & Positioning ---")
    complexity = prompt_choice("Complexity Tier", ["standard", "intricate", "masterpiece"])
    season = prompt_choice("Demand Season", list(DEMAND_SEASONS.keys()))
    hours = prompt_float("Confirm labor hours per unit", voice_data["estimated_hours"])
    mat_cost = prompt_float("Confirm material cost per unit (INR)", voice_data["material_cost_inr"])
    voice_data["estimated_hours"] = hours
    voice_data["material_cost_inr"] = mat_cost

    pricing = EchoWeave.model_pricing(category, mat_cost, hours, complexity, season)
    listing = EchoWeave.compose_multilingual_listing(artisan, lens_data, voice_data, pricing)

    record = {
        "created_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
        "artisan": artisan,
        "voice_weaver": voice_data,
        "craft_lens": lens_data,
        "echo_weave": listing,
    }
    catalog.append(record)
    display_listing(record)


def display_listing(rec):
    lens = rec["craft_lens"]
    echo = rec["echo_weave"]
    p = echo["pricing"]

    print("\n" + "=" * 74)
    print(f"ARTECHO VERIFIED LISTING | SKU: {lens['sku']}")
    print("=" * 74)
    print(f"Headline        : {echo['headline']}")
    print(f"Artisan Cluster : {rec['artisan']} — {lens['origin_region']}")
    print(f"Authenticity    : {lens['authenticity_index']}/100 | Batch Qty: {echo['batch_quantity']} | Size: {echo['dimensions']}")
    print(f"Color Palette   : {', '.join(lens['color_palette'])} ({lens['finish_type']})")

    print("\n[English Listing Copy]")
    print(f"  {echo['description_en']}")
    print(f"\n[Regional Taglines]\n  ML: {echo['tagline_ml']}\n  HI: {echo['tagline_hi']}")

    print(f"\n[Fair-Trade Economics — {p['season_label']}]")
    print(f"  Direct-to-Consumer Price : Rs. {p['recommended_d2c_inr']:,} (Boutique/Export: Rs. {p['boutique_export_inr']:,})")
    print(f"  ArtEcho Artisan Payout   : Rs. {p['artecho_artisan_payout_inr']:,.2f} ({p['artecho_share_pct']}% of retail)")
    print(f"  Traditional Middleman    : Rs. {p['traditional_payout_inr']:,.2f} (~34% benchmark)")
    print(f"  Net Artisan Income Gain  : +Rs. {p['net_artisan_uplift_inr']:,.2f} per unit")
    print(f"\nSEO Tags: {' '.join(echo['seo_tags'])}")
    print("=" * 74)


def show_cluster_analytics(catalog):
    if not catalog:
        print("\n[!] No products in catalog yet. Onboard at least one item first.")
        return

    total_units = sum(r["echo_weave"]["batch_quantity"] for r in catalog)
    total_d2c_value = sum(r["echo_weave"]["pricing"]["recommended_d2c_inr"] * r["echo_weave"]["batch_quantity"] for r in catalog)
    total_artisan_payout = sum(r["echo_weave"]["pricing"]["artecho_artisan_payout_inr"] * r["echo_weave"]["batch_quantity"] for r in catalog)
    total_uplift = sum(r["echo_weave"]["pricing"]["net_uplift_inr"] * r["echo_weave"]["batch_quantity"] for r in catalog)
    avg_share = statistics.mean(r["echo_weave"]["pricing"]["artecho_share_pct"] for r in catalog)

    print("\n" + "=" * 66)
    print("ARTECHO COOPERATIVE IMPACT & CATALOG ANALYTICS")
    print("=" * 66)
    print(f"  Unique Product SKUs      : {len(catalog)}")
    print(f"  Total Batch Inventory    : {total_units} handcrafted units")
    print(f"  Total Catalog D2C Value  : Rs. {total_d2c_value:,.2f}")
    print(f"  Total Artisan Earnings   : Rs. {total_artisan_payout:,.2f} (Avg Share: {avg_share:.1f}%)")
    print(f"  Total Uplift vs Traders  : +Rs. {total_uplift:,.2f}")
    print("=" * 66)


def export_catalog(catalog):
    if not catalog:
        print("\n[!] Catalog is empty.")
        return

    with open("artecho_catalog.json", "w", encoding="utf-8") as jf:
        json.dump(catalog, jf, indent=2, ensure_ascii=False)

    with open("artecho_catalog.csv", "w", newline="", encoding="utf-8") as cf:
        writer = csv.writer(cf)
        writer.writerow([
            "SKU", "Created_At", "Artisan", "Title", "Category", "Region",
            "Authenticity_Index", "Batch_Qty", "D2C_Price_INR", "Artisan_Payout_INR", "Artisan_Share_Pct"
        ])
        for r in catalog:
            lens = r["craft_lens"]
            echo = r["echo_weave"]
            p = echo["pricing"]
            writer.writerow([
                lens["sku"], r["created_at"], r["artisan"], lens["title"], lens["category"],
                lens["origin_region"], lens["authenticity_index"], echo["batch_quantity"],
                p["recommended_d2c_inr"], p["artecho_artisan_payout_inr"], p["artecho_share_pct"]
            ])

    print("\n[+] Exported 'artecho_catalog.json' and 'artecho_catalog.csv'.")


def main():
    catalog = []
    print("==========================================================================")
    print("      ARTECHO | MULTILINGUAL ARTISAN MARKETPLACE & FAIR-TRADE ENGINE      ")
    print("==========================================================================")

    while True:
        print("\nMain Menu:")
        print("  1. Onboard New Artisan Product (VoiceWeaver -> CraftLens -> EchoWeave)")
        print("  2. View All Catalog Listings")
        print("  3. View Cooperative Impact & Fair-Trade Analytics")
        print("  4. Export Catalog (.json & .csv)")
        print("  5. Exit")

        choice = input("Choose option (1-5): ").strip()
        if choice == "1":
            onboard_product(catalog)
        elif choice == "2":
            if not catalog:
                print("\n[!] No listings yet.")
            else:
                for item in catalog:
                    display_listing(item)
        elif choice == "3":
            show_cluster_analytics(catalog)
        elif choice == "4":
            export_catalog(catalog)
        elif choice == "5":
            print("\nExiting ArtEcho.")
            break
        else:
            print("  [!] Enter 1-5.")


if __name__ == "__main__":
    main()
