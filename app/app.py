import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from flask import Flask, render_template, request, jsonify
import asyncio
from scraper import scrape_deals

app = Flask(__name__)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/deals', methods=['GET'])
def get_deals():
    zip_code = request.args.get('zip', '')
    budget = request.args.get('budget', None)

    if not zip_code:
        return jsonify({"error": "Zip code is required"}), 400

    try:
        deals = asyncio.run(scrape_deals(zip_code, budget))
        deals.sort(key=lambda x: x['price'])
        return jsonify({"deals": deals})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
