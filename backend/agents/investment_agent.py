class InvestmentAgent:
    def recommend_investment(self, profile):
        risk_tolerance = profile.get("risk_tolerance", "medium").lower()
        savings_rate = float(profile.get("savings_rate", 0) or 0)

        if risk_tolerance == "low":
            allocation = {
                "strategy": "capital preservation",
                "bonds": 60,
                "stocks": 25,
                "cash": 15,
            }
        elif risk_tolerance == "high":
            allocation = {
                "strategy": "growth-focused portfolio",
                "bonds": 20,
                "stocks": 65,
                "cash": 15,
            }
        else:
            allocation = {
                "strategy": "balanced growth",
                "bonds": 35,
                "stocks": 50,
                "cash": 15,
            }

        if savings_rate >= 25:
            allocation["extra_contribution"] = "Increase retirement contributions by 5%"
        else:
            allocation["extra_contribution"] = "Build emergency fund before increasing market exposure"

        return allocation
