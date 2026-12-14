import json
import os
import subprocess

class TarkovAPIAdapter:
    def __init__(self):
        self.api_url = "https://api.tarkov.dev/graphql"
        self.local_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "items.json")

    def _classify_styles(self, item_name, category_name, types_str):
        # If local DB already explicitly provided styles, use them
        name = item_name.lower()
        cat = category_name.lower()

        styles = set()

        # Guns
        if "gun" in types_str or "weapon" in cat or "rifle" in cat or "smg" in cat or "shotgun" in cat or "preset" in types_str:
            close_kw = ["smg", "shotgun", "pistol", "mp5", "mp7", "mp9", "p90", "vector", "ump", "pp-19", "vityaz", "kedr", "klin", "val", "sr-3m", "saiga", "mp-153", "mp-155", "mp-133", "m870", "ks-23", "ash-12", "cqb"]
            sniper_kw = ["sniper", "marksman", "mosin", "sv-98", "dvl", "m700", "t-5000", "axmc", "vpo-215", "sr-25", "rsass", "g28", "m1a", "svd", "vss", "mk-18", "mjolnir", "tx-15", "adar", "sks", "flir", "reap-ir"]
            if any(k in name or k in cat for k in close_kw):
                styles.add("close")
            if any(k in name or k in cat for k in sniper_kw):
                styles.add("sniper")
            if not styles or any(k in name or k in cat for k in ["assault", "m4a1", "hk416", "ak-", "akm", "rd-704", "mutant", "mk47", "scar", "spear", "mcx", "aug", "g36", "mdr"]):
                styles.add("balanced")
            return list(styles)

        # Armors
        if "armor" in types_str or "vest" in cat:
            if any(k in name for k in ["zabralo", "gen4", "korund", "redut", "thor", "defender", "osprey", "bagariy", "killa", "tagilla", "paca", "6b23", "slick"]):
                styles.add("close")
            if any(k in name for k in ["paca", "trooper", "gzhel", "hexgrid", "slick", "tv-110", "kirasa"]):
                styles.add("sniper")
            if not styles:
                styles.update(["balanced", "close", "sniper"])
            else:
                styles.add("balanced")
            return list(styles)

        # Helmets
        if "helmet" in types_str or "helmet" in cat:
            if any(k in name for k in ["altyn", "rys-t", "vulkan", "maska", "zsh", "exfil", "fast mt", "ssh-68", "tagilla", "killa"]):
                styles.add("close")
            if any(k in name for k in ["ssh-68", "ratnik", "6b47", "ulach", "bastion", "tc-2001", "tc-2002", "airframe", "gpnvg"]):
                styles.add("sniper")
            if not styles:
                styles.update(["balanced", "close", "sniper"])
            else:
                styles.add("balanced")
            return list(styles)

        # Rigs
        return ["balanced", "close", "sniper"]

    def get_items(self):
        # 1. Try local rich dataset first for guaranteed style metadata & high-tier modded presets
        local_items = []
        try:
            with open(self.local_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                local_items = list(data.values()) if isinstance(data, dict) else data
        except Exception as e:
            print(f"⚠️ 로컬 DB 로드 실패: {e}")

        # 2. Try live tarkov.dev GraphQL API via system curl (bypasses Python SSL EOF error)
        query = '{"query": "{ items(type: any) { name shortName types category { name } basePrice buyFor { price source } sellFor { price source } } }"}'
        live_items = []
        try:
            result = subprocess.run(
                [
                    "curl", "-s", "-m", "10", "-X", "POST", self.api_url,
                    "-H", "Content-Type: application/json",
                    "-d", query
                ],
                capture_output=True,
                text=True,
                encoding="utf-8"
            )
            if result.returncode == 0 and result.stdout:
                parsed = json.loads(result.stdout)
                live_items = parsed.get("data", {}).get("items", [])
                if live_items:
                    print(f"✅ 실시간 API 데이터 병합 성공: {len(live_items)}개")
        except Exception:
            pass

        # Merge live items + curated high-tier presets from local DB
        return live_items + local_items

    def get_loadout_items(self):
        all_items = self.get_items()
        items_by_category = {"gun": [], "armor": [], "helmet": [], "rig": []}

        if not all_items:
            return items_by_category

        seen_names = set()
        for item in all_items:
            name = item.get("name", "Unknown")
            if name in seen_names:
                continue

            buy_for = item.get("buyFor") or []
            buy_prices = [b.get("price", 0) for b in buy_for if b.get("price", 0) > 0]
            sell_for = item.get("sellFor") or []
            sell_prices = [s.get("price", 0) for s in sell_for if s.get("price", 0) > 0]

            if buy_prices:
                min_price = min(buy_prices)
            elif sell_prices:
                min_price = min(sell_prices)
            else:
                min_price = item.get("basePrice", 0)

            if min_price <= 0:
                continue

            item_name_lower = name.lower()
            category_name = item.get("category", {}).get("name", "") if item.get("category") else ""
            category_lower = category_name.lower()
            types_list = item.get("types", [])
            types_str = " ".join([str(t).lower() for t in types_list]) if isinstance(types_list, list) else str(types_list).lower()

            styles = item.get("styles") or self._classify_styles(name, category_name, types_str)

            item_data = {
                "name": name,
                "price": min_price,
                "shortName": item.get("shortName", ""),
                "styles": styles
            }

            if "gun" in types_str or "weapon" in category_lower or "preset" in types_str:
                if "ammo" not in types_str and "magazine" not in types_str and "part" not in types_str:
                    items_by_category["gun"].append(item_data)
                    seen_names.add(name)
            elif "armor" in types_str or "vest" in category_lower:
                if "rig" not in types_str and "plate" not in item_name_lower:
                    items_by_category["armor"].append(item_data)
                    seen_names.add(name)
            elif "helmet" in types_str or "helmet" in category_lower:
                if "visor" not in item_name_lower and "mount" not in item_name_lower:
                    items_by_category["helmet"].append(item_data)
                    seen_names.add(name)
            elif "rig" in types_str or "tacticalrig" in types_str:
                items_by_category["rig"].append(item_data)
                seen_names.add(name)

        print(f"✅ 분류 완료: 무기 {len(items_by_category['gun'])}개 | 방어구 {len(items_by_category['armor'])}개 | 헬멧 {len(items_by_category['helmet'])}개 | 리그 {len(items_by_category['rig'])}개")
        return items_by_category
