from flask import Flask, redirect, session, url_for, render_template, request, flash
from database import db
from models import *

app = Flask(__name__)

app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///Trakking.db"
app.config["SECRET_KEY"] = "your_secret_key"

db.init_app(app)



@app.route("/test")
def test():
    return render_template("test.html")


if __name__ == "__main__":

    with app.app_context():

        db.create_all()

        admin = User.query.filter_by(role="admin").first()

        if not admin:

            admin = User(
                username="admin",
                email="admin@gmail.com",
                role="admin",
                is_approved=True
            )

            admin.set_password("admin123")

            db.session.add(admin)
            db.session.commit()

            print("Admin account created.")

        else:
            print("Admin already exists.")

    app.run(debug=True)