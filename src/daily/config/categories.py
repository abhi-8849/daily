"""
Investment-Focused News Categories for Stock Picking

Path: daily/config/categories.py
"""

# ============================================================================
# INVESTMENT CATEGORIES (PRIORITY)
# ============================================================================

INVESTMENT_CATEGORIES = {
    "Artificial Intelligence & Machine Learning": [
        "Generative AI & LLMs",
        "AI Infrastructure & Chips",
        "Enterprise AI Solutions",
        "AI in Healthcare & Drug Discovery",
        "Autonomous Systems & Robotics"
    ],
    "Quantum Computing & Advanced Computing": [
        "Quantum Hardware & Software",
        "Quantum Cryptography",
        "High-Performance Computing",
        "Edge Computing",
        "Neuromorphic Computing"
    ],
    "Semiconductors & Hardware": [
        "Chip Manufacturing & Foundries",
        "Chip Design & IP",
        "Memory & Storage Technology",
        "Advanced Packaging",
        "Semiconductor Equipment"
    ],
    "Clean Energy & Renewables": [
        "Solar & Wind Technology",
        "Energy Storage & Batteries",
        "Hydrogen Economy",
        "Nuclear & Fusion Energy",
        "Grid Modernization & Smart Grid"
    ],
    "Electric Vehicles & Mobility": [
        "EV Manufacturers",
        "EV Battery Technology",
        "Charging Infrastructure",
        "Autonomous Driving Technology",
        "Shared Mobility & Transportation"
    ],
    "Biotechnology & Life Sciences": [
        "Gene Therapy & CRISPR",
        "Immunotherapy & Cancer Treatment",
        "Personalized Medicine",
        "Bioinformatics & Computational Biology",
        "Synthetic Biology"
    ],
    "Healthcare Innovation & Digital Health": [
        "Telemedicine & Remote Care",
        "Medical Devices & Diagnostics",
        "Health Data & Analytics",
        "Mental Health Tech",
        "Preventive Healthcare"
    ],
    "Space Technology & Aerospace": [
        "Satellite Technology & Broadband",
        "Space Exploration & Mining",
        "Launch Services",
        "Space Manufacturing",
        "Defense & Aerospace Systems"
    ],
    "Fintech & Digital Banking": [
        "Digital Payments & UPI",
        "Neobanks & Challenger Banks",
        "Lending & Credit Tech",
        "Wealth Management & Robo-Advisors",
        "Insurance Tech (InsurTech)"
    ],
    "Blockchain & Digital Assets": [
        "Cryptocurrency Infrastructure",
        "DeFi (Decentralized Finance)",
        "NFTs & Digital Ownership",
        "Enterprise Blockchain Solutions",
        "CBDCs & Digital Currencies"
    ],
    "Cloud Computing & Infrastructure": [
        "Public Cloud Platforms",
        "Multi-Cloud & Hybrid Solutions",
        "Cloud Security",
        "Serverless & Edge Computing",
        "Cloud-Native Development"
    ],
    "Cybersecurity & Data Privacy": [
        "Network Security",
        "Identity & Access Management",
        "Zero Trust Security",
        "Cloud Security",
        "Threat Intelligence & Detection"
    ],
    "E-commerce & Retail Tech": [
        "Direct-to-Consumer Brands",
        "Quick Commerce & Delivery",
        "Social Commerce",
        "Retail Automation",
        "Supply Chain Technology"
    ],
    "Entertainment & Gaming": [
        "Cloud Gaming & Streaming",
        "Metaverse & Virtual Worlds",
        "Esports",
        "Content Creation & Streaming",
        "Interactive Entertainment"
    ],
    "Education Technology (EdTech)": [
        "Online Learning Platforms",
        "Corporate Training & Upskilling",
        "K-12 Digital Education",
        "Higher Education Tech",
        "Language Learning & Skill Development"
    ],
    "Agriculture Technology (AgriTech)": [
        "Precision Farming",
        "Vertical Farming & Indoor Agriculture",
        "Agricultural Biotech",
        "Farm Management Software",
        "Food Supply Chain Tech"
    ],
    "Real Estate & PropTech": [
        "Smart Buildings & IoT",
        "Real Estate Platforms",
        "Construction Tech",
        "Property Management Software",
        "Co-living & Co-working"
    ],
    "Manufacturing & Industry 4.0": [
        "Industrial IoT",
        "3D Printing & Additive Manufacturing",
        "Factory Automation",
        "Supply Chain Optimization",
        "Predictive Maintenance"
    ],
    "Water Technology & Sustainability": [
        "Water Purification & Treatment",
        "Desalination Technology",
        "Water Management & Conservation",
        "Wastewater Recycling",
        "Smart Water Infrastructure"
    ],
    "Defense & National Security": [
        "Cybersecurity & Intelligence",
        "Unmanned Systems & Drones",
        "Military Technology",
        "Border Security Tech",
        "Counter-Terrorism Solutions"
    ],
    "General Business News": [
        "General Economic News",
        "Unemployment Reports",
        "Consumer Sentiment",
        "General Market Commentary",
        "Non-Tech Business News"
    ]
}

# ============================================================================
# GENERAL CATEGORIES (NON-PRIORITY)
# ============================================================================

GENERAL_CATEGORIES = {
    "Politics & Elections": [
        "National Politics",
        "International Relations",
        "Elections & Campaigns",
        "Political Parties",
        "Government Administration"
    ],
    "Sports & Athletics": [
        "Cricket",
        "Football & Soccer",
        "Tennis & Badminton",
        "Olympics & Championships",
        "Local Sports"
    ],
    "Entertainment & Celebrity": [
        "Movies & Cinema",
        "Television Shows",
        "Music & Concerts",
        "Celebrity News",
        "Awards & Events"
    ],
    "Crime & Law Enforcement": [
        "Criminal Cases",
        "Police & Investigation",
        "Court Rulings",
        "Legal Affairs",
        "Accidents & Incidents"
    ],
    "Weather & Natural Disasters": [
        "Weather Forecasts",
        "Storms & Hurricanes",
        "Earthquakes",
        "Floods & Droughts",
        "Climate Events"
    ],
    "Social Issues & Activism": [
        "Social Justice",
        "Protests & Demonstrations",
        "Human Rights",
        "Gender & Equality",
        "Community Issues"
    ],
    "Religion & Spirituality": [
        "Religious Events",
        "Spiritual Leaders",
        "Places of Worship",
        "Faith-based News",
        "Religious Conflicts"
    ],
    "Lifestyle & Culture": [
        "Fashion & Beauty",
        "Food & Dining",
        "Travel & Tourism",
        "Home & Garden",
        "Hobbies & Leisure"
    ],
    "Opinion & Editorial": [
        "Editorials",
        "Opinion Pieces",
        "Letters to Editor",
        "Commentary",
        "Analysis & Perspective"
    ]
}


# ============================================================================
# FLAT SUBCATEGORY LISTS (Pre-generated)
# ============================================================================

def flatten_categories(categories: dict[str, list[str]]) -> list[str]:
    """Flatten category dict into 'Main > Sub' format."""
    return [
        f"{main} > {sub}"
        for main, subs in categories.items()
        for sub in subs
    ]


# ============================================================================
# HELPER FUNCTION
# ============================================================================

def is_investment_category(category: str) -> bool:
    """
    Check if category is investment-related.

    Args:
        category: Main category name (e.g., "Artificial Intelligence & Machine Learning")

    Returns:
        True if investment-related

    Example:
        >>> is_investment_category("Artificial Intelligence & Machine Learning")
        True
        >>> is_investment_category("Sports & Athletics")
        False
    """
    return category in INVESTMENT_MAIN_CATEGORIES


def split_category(full_category: str) -> tuple[str, str]:
    """
    Split full category into main and subcategory.

    Args:
        full_category: "Main Category > Subcategory" format

    Returns:
        (main_category, subcategory) tuple

    Example:
        >>> split_category("AI & Machine Learning > Generative AI & LLMs")
        ("Artificial Intelligence & Machine Learning", "Generative AI & LLMs")
    """
    if " > " in full_category:
        parts = full_category.split(" > ", 1)
        return parts[0].strip(), parts[1].strip()
    else:
        # No subcategory - return main as both
        return full_category.strip(), full_category.strip()


# Usage
INVESTMENT_SUBCATEGORIES = flatten_categories(INVESTMENT_CATEGORIES)
GENERAL_SUBCATEGORIES = flatten_categories(GENERAL_CATEGORIES)
ALL_SUBCATEGORIES = INVESTMENT_SUBCATEGORIES + GENERAL_SUBCATEGORIES

# Investment main categories (for quick lookup)
INVESTMENT_MAIN_CATEGORIES = set(INVESTMENT_CATEGORIES.keys())
