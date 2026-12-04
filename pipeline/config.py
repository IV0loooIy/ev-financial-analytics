from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
SQL = ROOT / "sql"
SNAPSHOT = ROOT / "web/public/snapshot.json"
AS_OF = "2026-12-03"
COMPANIES = {
    "LI": ("Li Auto", "理想", "0001791706", "CNY"),
    "NIO": ("NIO", "蔚来", "0001736541", "CNY"),
    "XPEV": ("XPeng", "小鹏", "0001810997", "CNY"),
    "TSLA": ("Tesla", "特斯拉", "0001318605", "USD"),
}
# Unsegmented US GAAP concepts only. ProfitLoss includes noncontrolling interests.
TAGS = {
    "revenue": ["RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues", "SalesRevenueNet"],
    "cost_of_revenue": ["CostOfRevenue", "CostOfGoodsAndServicesSold"],
    "gross_profit": ["GrossProfit"],
    "operating_income": ["OperatingIncomeLoss"],
    "net_income": ["ProfitLoss"],
    "research_and_development": ["ResearchAndDevelopmentExpense"],
    "operating_cash_flow": ["NetCashProvidedByUsedInOperatingActivities"],
}
DEFINITIONS = {
    "revenue": ("Revenue", "Consolidated revenue from all business lines.", ["revenue"], "amount"),
    "growth": ("Revenue growth YoY", "Current revenue / previous calendar-year revenue − 1. Requires a positive prior-year base.", ["revenue", "prior_revenue"], "ratio"),
    "gross_margin": ("Gross margin", "Consolidated gross profit / revenue.", ["gross_profit", "revenue"], "ratio"),
    "operating_margin": ("Operating margin", "Operating income or loss / revenue.", ["operating_income", "revenue"], "ratio"),
    "net_margin": ("Net margin", "Consolidated net income or loss before attribution / revenue.", ["net_income", "revenue"], "ratio"),
    "rd_ratio": ("R&D / revenue", "Research and development expense / revenue.", ["research_and_development", "revenue"], "ratio"),
    "operating_cash_flow": ("Operating cash flow", "Net cash from operating activities, including working-capital movements.", ["operating_cash_flow"], "amount"),
    "ocf_ratio": ("Operating cash flow / revenue", "Net cash from operating activities / revenue.", ["operating_cash_flow", "revenue"], "ratio"),
}
