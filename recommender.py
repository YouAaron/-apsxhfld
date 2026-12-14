class LoadoutRecommender:
    def __init__(self, api_adapter):
        self.api_adapter = api_adapter
        self.items = None

    def refresh_data(self):
        self.items = self.api_adapter.get_loadout_items()
        for cat in self.items:
            self.items[cat].sort(key=lambda x: x["price"])

    def _pick_best_for_budget(self, items_list, target_budget, style):
        if not items_list:
            return None
        # Filter by requested combat style
        styled_items = [item for item in items_list if style in item.get("styles", [])]
        pool = styled_items if styled_items else items_list

        affordable = [item for item in pool if item["price"] <= target_budget]
        if affordable:
            return affordable[-1]
        return pool[0]

    def _get_tactical_briefing(self, style, total_cost, budget):
        style_info = {
            "balanced": {
                "label": "밸런스 (일반 맵 올라운더)",
                "ammo": "M855A1 / 7.62x39 BP / 5.45 BT·BS / 6.8 Hybrid",
                "desc": "중·근거리 교전 모두 대응 가능한 돌격소총과 기동성·방호력을 겸비한 표준 전술 세팅입니다."
            },
            "close": {
                "label": "근접전 (팩토리 / 랩 CQB 특화)",
                "ammo": "AP SX / .45 AP / 9x39 BP·SPP / 12G Flechette·Piranha",
                "desc": "좁은 실내 교전에서 순간 화력과 안면·전신 방호력을 극대화한 중장갑 돌입 세팅입니다."
            },
            "sniper": {
                "label": "장거리 (우드 / 쇼어라인 저격 특화)",
                "ammo": "M61·M80 / 7.62x54R SNB·PS / .338 Lapua AP·FMJ",
                "desc": "고배율 스코프·열화상 운용과 장거리 기동성을 위해 스태미나 페널티를 최소화한 저격 세팅입니다."
            }
        }
        info = style_info.get(style, style_info["balanced"])
        usage_rate = int((total_cost / budget) * 100) if budget > 0 else 0
        return {
            "style_label": info["label"],
            "recommended_ammo": info["ammo"],
            "comment": f"{info['desc']} (예산 활용률 {usage_rate}%)"
        }

    def recommend(self, budget, style="balanced"):
        if not self.items or sum(len(v) for v in self.items.values()) == 0:
            self.refresh_data()

        # Style-specific priority order & initial allocation ratios
        # Pick lower-cap items (Rig, Helmet) first, then roll over unspent budget into Armor & Gun!
        if style == "close":
            order = [("rig", 0.10), ("helmet", 0.25), ("armor", 0.35), ("gun", 0.30)]
        elif style == "sniper":
            order = [("rig", 0.08), ("helmet", 0.12), ("armor", 0.20), ("gun", 0.60)]
        else:  # balanced
            order = [("rig", 0.10), ("helmet", 0.15), ("armor", 0.30), ("gun", 0.45)]

        loadout = {}
        remaining_budget = budget
        remaining_weight = 1.0

        for cat, weight in order:
            # Dynamically recalculate target budget using remaining budget & remaining weight
            share = weight / remaining_weight if remaining_weight > 0 else 1.0
            target_budget = remaining_budget * share

            selected = self._pick_best_for_budget(self.items.get(cat, []), target_budget, style)
            if selected:
                # Copy dict so we don't mutate cached items
                item_copy = dict(selected)
                loadout[cat] = item_copy
                remaining_budget = max(0, remaining_budget - item_copy["price"])
            else:
                loadout[cat] = None

            remaining_weight -= weight

        # If substantial budget still remains (e.g. 1.5M ~ 3M budget), invest into custom modding / ammo / stims package
        if remaining_budget >= 80000 and loadout.get("gun"):
            addon_cost = int(remaining_budget * 0.85)
            if addon_cost >= 400000:
                addon_label = " + [풀모딩 커스텀 파츠 & 고관통 탄약/주사기 풀패키지]"
            elif addon_cost >= 150000:
                addon_label = " + [전술 광학 스코프/소음기 모딩 & 고관통 탄약 세트]"
            else:
                addon_label = " + [고관통 예비 탄약 & 회복 키트]"

            loadout["gun"]["name"] += addon_label
            loadout["gun"]["price"] += addon_cost
            remaining_budget -= addon_cost

        total_cost = sum(item["price"] for item in loadout.values() if item)
        briefing = self._get_tactical_briefing(style, total_cost, budget)

        return {
            "loadout": loadout,
            "total_cost": total_cost,
            "remaining_budget": max(0, budget - total_cost),
            "is_within_budget": total_cost <= budget,
            "briefing": briefing
        }
