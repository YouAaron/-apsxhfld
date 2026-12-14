from flask import Flask, render_template, request, jsonify
from api_adapter import TarkovAPIAdapter
from recommender import LoadoutRecommender

app = Flask(__name__)

adapter = TarkovAPIAdapter()
recommender = LoadoutRecommender(adapter)

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/recommend", methods=["POST"])
def get_recommendation():
    data = request.json
    budget = int(data.get("budget", 500000))
    style = data.get("style", "balanced")

    result = recommender.recommend(budget, style)
    return jsonify(result)

if __name__ == "__main__":
    print("=" * 50)
    print("🚀 Tarkov Loadout Advisor V2 서버 시작 준비")
    recommender.refresh_data()
    print("🚀 준비 완료! http://localhost:5000 접속")
    print("=" * 50)
    app.run(debug=True, port=5000)
