from flask import Flask
from routes.routes import blueprints
import os

app = Flask(__name__, template_folder="templates")
app.secret_key = os.getenv("SECRET_KEY", "dev-secret")
app.register_blueprint(blueprints)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000,load_dotenv=True, debug=True)
