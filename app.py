from chatbot import chat_bp
from flask import Flask, jsonify
from flask_cors import CORS
from pymongo import MongoClient

app = Flask(__name__)
app.register_blueprint(chat_bp)
print(app.url_map)


CORS(app)

client = MongoClient("mongodb+srv://rithchhay4_db_user:rith123@cluster0.gd78u9q.mongodb.net/?appName=Cluster0")
db = client["coffee_app"]
collection = db["products"]

@app.get("/random_drink")
def random_drink():
    doc = collection.aggregate([
        {"$sample": {"size": 1}},
        {"$project": {
            "_id": 0,
            "name": 1,
            "price": 1,
            "description": {"$ifNull": ["$description", ""]},
            "imageUrl": {"$ifNull": ["$img", "$image"]}
        }}
    ]).next()
    return jsonify(doc), 200
@app.get("/ping")
def ping():
    print("PING from client")
    return jsonify({"ok": True}), 200
@app.get("/drinks")
def get_drinks():
    docs = list(collection.aggregate([
        {"$project": {
            "_id": 0,
            "name": 1,
            "price": 1,
            "description": {"$ifNull": ["$description", ""]},
            "imageUrl": {"$ifNull": ["$img", "$image"]}
        }}
    ]))
    return jsonify(docs), 200

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001, debug=False, use_reloader=False)
