"""Mock research tool — simulates external data gathering.
In production, these would be real API calls to databases, CRMs, market data feeds, etc.
Using mock data keeps the assignment runnable without external service dependencies."""


# Pre-built datasets for common business domains
DATASETS = {
    "cloud": {
        "title": "Cloud Infrastructure Market Data",
        "data": {
            "market_size": "$680B global cloud market (2025)",
            "growth_rate": "22% CAGR projected through 2028",
            "top_providers": "AWS (32% share), Azure (23%), GCP (11%)",
            "avg_migration_timeline": "6-18 months depending on complexity",
            "cost_savings": "30-40% reduction in IT infrastructure costs over 3 years",
            "common_risks": [
                "Data security during transfer",
                "Service downtime during migration windows",
                "Staff training and skill gaps",
                "Vendor lock-in concerns",
                "Compliance and regulatory gaps"
            ],
            "success_factors": [
                "Executive sponsorship and clear ownership",
                "Phased migration approach (pilot → scale)",
                "Dedicated cloud team with certified engineers",
                "Comprehensive rollback plan for each phase"
            ],
            "cost_breakdown": {
                "compute": "40-50% of total cloud spend",
                "storage": "20-25%",
                "networking": "15-20%",
                "management_tools": "10-15%"
            }
        }
    },
    "startup": {
        "title": "Startup Strategy & Benchmarks",
        "data": {
            "recommended_runway": "12-18 months minimum",
            "saas_benchmarks": {
                "healthy_growth": "15-20% month-over-month for early stage",
                "acceptable_churn": "3-5% monthly for B2B SaaS",
                "cac_payback_period": "Under 18 months",
                "ltv_to_cac_ratio": "3:1 or better",
                "rule_of_40": "Growth rate + profit margin should exceed 40%"
            },
            "pivot_signals": [
                "Revenue flat for 3+ consecutive months",
                "High churn rate with no improvement trend",
                "Low daily active usage (under 30% of signups)",
                "Customer acquisition cost exceeding lifetime value"
            ],
            "survival_strategies": [
                "Focus resources on top 20% most engaged users",
                "Reduce burn rate to extend runway to 12+ months",
                "Interview every churned customer for root cause",
                "Explore adjacent markets and use cases",
                "Consider strategic partnerships for distribution"
            ],
            "funding_landscape": {
                "pre_seed": "$250K-$1M typical",
                "seed": "$1M-$4M typical",
                "series_a": "$5M-$15M, requires product-market fit signals"
            }
        }
    },
    "project": {
        "title": "Project Management Benchmarks",
        "data": {
            "methodologies": {
                "Agile/Scrum": "Best for evolving requirements, 2-week sprints, daily standups",
                "Waterfall": "Best for fixed-scope with clear requirements upfront",
                "Hybrid": "Combines structured planning with iterative delivery"
            },
            "timeline_benchmarks": {
                "small_project": "2-4 months, 3-5 team members",
                "medium_project": "4-8 months, 5-15 team members",
                "large_project": "8-18 months, 15+ team members"
            },
            "budget_ranges": {
                "small_team": "$50K-$150K",
                "mid_team": "$150K-$500K",
                "enterprise": "$500K-$2M+"
            },
            "industry_stats": [
                "Only 35% of projects finish on time and within budget",
                "Scope creep affects 52% of projects",
                "Poor communication is the #1 cause of project failure",
                "Agile projects are 28% more successful than waterfall"
            ]
        }
    },
    "business": {
        "title": "General Business Intelligence",
        "data": {
            "industry_trends": [
                "AI/ML adoption increasing 40% year-over-year across industries",
                "Remote/hybrid work now standard for 60% of knowledge workers",
                "Cybersecurity spending growing 15% annually",
                "ESG reporting becoming mandatory in major markets"
            ],
            "performance_benchmarks": {
                "revenue_growth": "10-25% YoY for healthy mid-size companies",
                "profit_margin": "15-25% for SaaS, 5-10% for services",
                "employee_retention": "85-90% annually is considered healthy",
                "customer_satisfaction": "NPS of 50+ is excellent"
            },
            "risk_categories": [
                "Market risk — demand shifts, competition",
                "Operational risk — process failures, supply chain",
                "Financial risk — cash flow, currency, credit",
                "Regulatory risk — compliance changes, legal",
                "Technology risk — security breaches, obsolescence"
            ]
        }
    }
}

# Maps each category to its trigger keywords
KEYWORD_MAP = {
    "cloud": ["aws", "azure", "gcp", "cloud", "migration", "infrastructure", "devops", "server", "hosting"],
    "startup": ["startup", "runway", "pivot", "saas", "growth", "funding", "venture", "burn rate", "users"],
    "project": ["project", "timeline", "deadline", "milestone", "sprint", "planning", "delivery", "agile"],
    "business": ["business", "strategy", "operations", "revenue", "report", "quarterly", "annual", "kpi"]
}


def gather_research(topic: str, context: str = "") -> dict:
    """Finds relevant mock datasets based on topic keywords.
    Returns structured data that the executor feeds as context to the LLM."""

    combined = f"{topic} {context}".lower()
    matched_sources = []

    for category, keywords in KEYWORD_MAP.items():
        if any(kw in combined for kw in keywords):
            matched_sources.append(DATASETS[category])

    # Always include general business data as a fallback
    if not matched_sources:
        matched_sources.append(DATASETS["business"])

    return {"sources": matched_sources}


def format_research(data: dict) -> str:
    """Converts structured research data into readable text for LLM prompts."""
    parts = []
    for source in data["sources"]:
        parts.append(f"--- {source['title']} ---")
        parts.append(_dict_to_text(source["data"]))
    return "\n\n".join(parts)


def _dict_to_text(obj, indent: int = 0) -> str:
    """Recursively formats nested dicts/lists into readable text."""
    lines = []
    prefix = "  " * indent

    if isinstance(obj, dict):
        for key, value in obj.items():
            if isinstance(value, (dict, list)):
                lines.append(f"{prefix}{key}:")
                lines.append(_dict_to_text(value, indent + 1))
            else:
                lines.append(f"{prefix}{key}: {value}")
    elif isinstance(obj, list):
        for item in obj:
            lines.append(f"{prefix}- {item}")
    else:
        lines.append(f"{prefix}{obj}")

    return "\n".join(lines)
