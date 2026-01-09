"""
Investment-Focused News Categories for Stock Picking

Path: daily/config/categories.py
"""

# ============================================================================
# INVESTMENT CATEGORIES (PRIORITY)
# ============================================================================

INVESTMENT_CATEGORIES = {
    # Technology
    "Artificial Intelligence": [
        "Generative AI, LLMs",
        "AI Infrastructure, Chips",
        "Enterprise AI Solutions",
        "AI in Healthcare, Drug Discovery",
        "Autonomous Systems, Robotics",
        "Physical AI"
        "Other"
    ],

    "Advanced Computing": [
        "Quantum Hardware, Software",
        "Quantum Cryptography",
        "High-Performance Computing",
        "Edge Computing",
        "Neuromorphic Computing",
        "Other"
    ],

    "Semiconductors": [
        "Chip Manufacturing, Foundries",
        "Chip Design, IP",
        "Memory, Storage Technology",
        "Advanced Packaging",
        "Semiconductor Equipment",
        "Other"
    ],

    "Cloud Computing": [
        "Public Cloud Platforms",
        "Multi-Cloud, Hybrid Solutions",
        "Cloud Security",
        "Serverless, Edge Computing",
        "Cloud-Native Development",
        "Other"
    ],

    "Cybersecurity": [
        "Network Security",
        "Identity, Access Management",
        "Zero Trust Security",
        "Cloud Security",
        "Threat Intelligence, Detection",
        "Other"
    ],

    # Energy & Transportation
    "Energy": [
        "Solar, Wind",
        "Energy Storage, Batteries",
        "Hydrogen",
        "Nuclear, Fusion",
        "Oil, Gas",
        "Coal, Thermal Power",
        "Grid Modernization",
        "Other"
    ],

    "Automotive": [
        "Electric Vehicles",
        "EV Battery Technology",
        "Charging Infrastructure",
        "Autonomous Driving",
        "ICE Manufacturers",
        "Two-Wheeler Manufacturers",
        "Auto Components, Parts",
        "Commercial Vehicles",
        "Shared Mobility",
        "Other"
    ],

    "Space": [
        "Satellite Technology",
        "Space Exploration, Mining",
        "Launch Services",
        "Defense Aerospace",
        "ISRO, Spacex, Ariane"
        "Other"
    ],

    # Finance
    "Banking": [
        "Commercial Banking",
        "Investment Banking, Capital Markets",
        "Microfinance, Rural Banking",
        "Banking Technology",
        "Credit, Lending",
        "Other"
    ],

    "Fintech": [
        "Digital Payments, UPI",
        "Neobanks, Challenger Banks",
        "Lending, Credit Tech",
        "Wealth Management, Robo-Advisors",
        "Insurance Tech",
        "Other"
    ],

    "Blockchain": [
        "Cryptocurrency Infrastructure",
        "Decentralized Finance",
        "NFTs, Digital Ownership",
        "Enterprise Blockchain",
        "Digital Currencies, CBDCs",
        "Other"
    ],

    # Healthcare
    "Biotechnology": [
        "Gene Therapy, CRISPR",
        "Immunotherapy, Cancer Treatment",
        "Personalized Medicine",
        "Bioinformatics",
        "Synthetic Biology",
        "Drug Manufacturing",
        "Other"
    ],

    "Healthcare Technology": [
        "Telemedicine, Remote Care",
        "Medical Devices, Diagnostics",
        "Health Data, Analytics",
        "Mental Health Tech",
        "Preventive Healthcare",
        "Other"
    ],

    # Consumer & Retail
    "E-commerce": [
        "Direct-to-Consumer Brands",
        "Quick Commerce, Delivery",
        "Social Commerce",
        "Retail Automation",
        "Supply Chain Technology",
        "Other"
    ],

    "Education Technology": [
        "Online Learning Platforms",
        "Corporate Training, Upskilling",
        "K-12 Digital Education",
        "Higher Education Tech",
        "Language Learning",
        "Other"
    ],

    "Infrastructure": [
        "Roads, Highways",
        "Ports, Airports",
        "Railway Infrastructure",
        "Urban Infrastructure, PPP",
        "Heavy Engineering, EPC",
        "Logistics, Supply Chain",
        "Other"
    ],

    "Manufacturing": [
        "Industrial IoT",
        "3D Printing, Additive Manufacturing",
        "Factory Automation",
        "Supply Chain Optimization",
        "Predictive Maintenance",
        "Other"
    ],

    "Agriculture Technology": [
        "Precision Farming",
        "Vertical Farming, Indoor Agriculture",
        "Agricultural Biotech",
        "Farm Management Software",
        "Food Supply Chain Tech",
        "Other"
    ],

    # Other Sectors
    "Telecommunications": [
        "5G, 6G Infrastructure",
        "Satellite Broadband",
        "Network Operators",
        "Fiber Optics",
        "IoT Connectivity",
        "Other"
    ],

    "Materials, Commodities": [
        "Silver, Gold, Uranium"
        "Steel, Metals",
        "Mining, Minerals",
        "Chemicals, Petrochemicals",
        "Building Materials",
        "Commodity Trading",
        "Other"
    ],

    "Water Technology": [
        "Water Purification, Treatment",
        "Desalination Technology",
        "Water Management, Conservation",
        "Wastewater Recycling",
        "Smart Water Infrastructure",
        "Other"
    ],

    "Defense": [
        "Cybersecurity, Intelligence",
        "Unmanned Systems, Drones",
        "Military Technology",
        "Border Security Tech",
        "Counter-Terrorism Solutions",
        "Other"
    ],

    "Macroeconomics": [
        "Market Commentary",
        "Economic Policy",
        "Corporate Earnings",
        "Interest Rates, Inflation",
        "Forex, Currency Markets",
        "Commodity Markets",
        "Other"
    ],

    "Uncategorized Investment": [
        "Pending Classification",
        "Mixed Sectors",
        "Emerging Trends",
        "Other"
    ]
}

GENERAL_CATEGORIES = {
    "Politics": [
        "National Politics",
        "International Relations",
        "Elections, Campaigns",
        "Political Parties",
        "Government Administration",
        "Other"
    ],

    "Aviation": [
        "Commercial Airlines",
        "Aircraft Manufacturing",
        "Airports, Ground Services",
        "Other"
    ],

    "Food, Beverage": [
        "Quick Service Restaurants",
        "FMCG, Packaged Foods",
        "Food Processing, Manufacturing",
        "Beverage Industry",
        "Food Retail, Distribution",
        "Other"
    ],

    # Infrastructure & Industrial
    "Real Estate": [
        "Smart Buildings, IoT",
        "Real Estate Platforms",
        "Construction Tech",
        "Property Management Software",
        "Co-living, Co-working",
        "Other"
    ],

    "Sports": [
        "Cricket",
        "Football, Soccer",
        "Tennis, Badminton",
        "Olympics, Championships",
        "Local Sports",
        "Other"
    ],

    "Entertainment": [
        "Movies, Cinema",
        "Television Shows",
        "Music, Concerts",
        "Celebrity News",
        "Awards, Events",
        "Other"
    ],

    "Gaming": [
        "Cloud Gaming, Streaming",
        "Metaverse, Virtual Worlds",
        "Esports",
        "Content Creation, Streaming",
        "Interactive Entertainment",
        "Other"
    ],

    "Crime": [
        "Criminal Cases",
        "Police, Investigation",
        "Court Rulings",
        "Legal Affairs",
        "Accidents, Incidents",
        "Other"
    ],

    "Weather": [
        "Weather Forecasts",
        "Storms, Hurricanes",
        "Earthquakes",
        "Floods, Droughts",
        "Climate Events",
        "Other"
    ],

    "Social Issues": [
        "Social Justice",
        "Protests, Demonstrations",
        "Human Rights",
        "Gender, Equality",
        "Community Issues",
        "Other"
    ],

    "Religion": [
        "Religious Events",
        "Spiritual Leaders",
        "Places of Worship",
        "Faith-based News",
        "Religious Conflicts",
        "Other"
    ],

    "Lifestyle": [
        "Fashion, Beauty",
        "Food, Dining",
        "Travel, Tourism",
        "Home, Garden",
        "Hobbies, Leisure",
        "Other"
    ],

    "Opinion": [
        "Editorials",
        "Opinion Pieces",
        "Letters to Editor",
        "Commentary",
        "Analysis, Perspective",
        "Other"
    ],

    "Other": [
        "Uncategorized",
        "Mixed Topics",
        "General News"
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
