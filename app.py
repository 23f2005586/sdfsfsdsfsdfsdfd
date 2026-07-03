from flask import Flask
from database import db
from models import *


app=Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///Trakking.db"


db.init_app(app)

with app.app_context():
    db.create_all()
    admin=User.query.filter_by(role="admin").first()
    if not admin:
        user=User(username="admin",
                  email="admin@gmail.com",
                  role="admin",
                  is_approved="True"
                  )
        user.set_password("admin123")
        db.session.add(user)
        db.session.commit()
if __name__=="__main__":
    app.run(debug=True)