"""
This module takes care of starting the API Server, Loading the DB and Adding the endpoints
"""
import os
from flask import Flask, request, jsonify
from flask_migrate import Migrate
from flask_swagger import swagger
from flask_cors import CORS
from utils import APIException, generate_sitemap
from admin import setup_admin
from models import db, User, Character, Planet, Favorite

app = Flask(__name__)
app.url_map.strict_slashes = False

db_url = os.getenv("DATABASE_URL")
if db_url is not None:
    app.config['SQLALCHEMY_DATABASE_URI'] = db_url.replace("postgres://", "postgresql://")
else:
    app.config['SQLALCHEMY_DATABASE_URI'] = "sqlite:////tmp/test.db"
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

MIGRATE = Migrate(app, db)
db.init_app(app)
CORS(app)
setup_admin(app)


@app.errorhandler(APIException)
def handle_invalid_usage(error):
    return jsonify(error.to_dict()), error.status_code


@app.route('/')
def sitemap():
    return generate_sitemap(app)


# ─── PEOPLE ───────────────────────────────────────────────────────────────────

@app.route('/people', methods=['GET'])
def get_people():
    characters = Character.query.all()
    return jsonify([c.serialize() for c in characters]), 200


@app.route('/people/<int:people_id>', methods=['GET'])
def get_person(people_id):
    character = db.get_or_404(Character, people_id)
    return jsonify(character.serialize()), 200


# ─── PLANETS ──────────────────────────────────────────────────────────────────

@app.route('/planets', methods=['GET'])
def get_planets():
    planets = Planet.query.all()
    return jsonify([p.serialize() for p in planets]), 200


@app.route('/planets/<int:planet_id>', methods=['GET'])
def get_planet(planet_id):
    planet = db.get_or_404(Planet, planet_id)
    return jsonify(planet.serialize()), 200


# ─── USERS ────────────────────────────────────────────────────────────────────

@app.route('/users', methods=['GET'])
def get_users():
    users = User.query.all()
    return jsonify([u.serialize() for u in users]), 200


@app.route('/users/favorites', methods=['GET'])
def get_user_favorites():
    user_id = request.args.get('user_id', type=int)
    if not user_id:
        return jsonify({"error": "user_id query param is required"}), 400
    db.get_or_404(User, user_id)
    favorites = Favorite.query.filter_by(user_id=user_id).all()
    return jsonify([f.serialize() for f in favorites]), 200


# ─── FAVORITES ────────────────────────────────────────────────────────────────

@app.route('/favorite/planet/<int:planet_id>', methods=['POST'])
def add_favorite_planet(planet_id):
    body = request.get_json()
    if not body or not body.get('user_id'):
        return jsonify({"error": "user_id is required in the body"}), 400

    user_id = body['user_id']
    db.get_or_404(User, user_id)
    db.get_or_404(Planet, planet_id)

    existing = Favorite.query.filter_by(user_id=user_id, planet_id=planet_id).first()
    if existing:
        return jsonify({"error": "Planet already in favorites"}), 409

    favorite = Favorite(user_id=user_id, planet_id=planet_id)
    db.session.add(favorite)
    db.session.commit()
    return jsonify(favorite.serialize()), 201


@app.route('/favorite/people/<int:people_id>', methods=['POST'])
def add_favorite_people(people_id):
    body = request.get_json()
    if not body or not body.get('user_id'):
        return jsonify({"error": "user_id is required in the body"}), 400

    user_id = body['user_id']
    db.get_or_404(User, user_id)
    db.get_or_404(Character, people_id)

    existing = Favorite.query.filter_by(user_id=user_id, character_id=people_id).first()
    if existing:
        return jsonify({"error": "Character already in favorites"}), 409

    favorite = Favorite(user_id=user_id, character_id=people_id)
    db.session.add(favorite)
    db.session.commit()
    return jsonify(favorite.serialize()), 201


@app.route('/favorite/planet/<int:planet_id>', methods=['DELETE'])
def delete_favorite_planet(planet_id):
    body = request.get_json()
    if not body or not body.get('user_id'):
        return jsonify({"error": "user_id is required in the body"}), 400

    user_id = body['user_id']
    favorite = Favorite.query.filter_by(user_id=user_id, planet_id=planet_id).first()
    if not favorite:
        return jsonify({"error": "Favorite not found"}), 404

    db.session.delete(favorite)
    db.session.commit()
    return jsonify({"message": "Favorite deleted"}), 200


@app.route('/favorite/people/<int:people_id>', methods=['DELETE'])
def delete_favorite_people(people_id):
    body = request.get_json()
    if not body or not body.get('user_id'):
        return jsonify({"error": "user_id is required in the body"}), 400

    user_id = body['user_id']
    favorite = Favorite.query.filter_by(user_id=user_id, character_id=people_id).first()
    if not favorite:
        return jsonify({"error": "Favorite not found"}), 404

    db.session.delete(favorite)
    db.session.commit()
    return jsonify({"message": "Favorite deleted"}), 200


if __name__ == '__main__':
    PORT = int(os.environ.get('PORT', 3000))
    app.run(host='0.0.0.0', port=PORT, debug=False)
