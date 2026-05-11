from flask import Flask
from routes.fixed_window import limit_1
from routes.sliding_window import limit_2

app = Flask(__name__)

app.register_blueprint(limit_1)
app.register_blueprint(limit_2)

if __name__ == '__main__':
    app.run(debug=True)

