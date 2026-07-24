from database import db
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(), unique=True, nullable=False)
    email = db.Column(db.String(), unique=True, nullable=False)
    password = db.Column(db.String(), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="trekker")
    bookings = db.relationship("Booking", backref="user")
    staff_profile = db.relationship("StaffProfile", backref="user", uselist=False)
    is_approved = db.Column(db.Boolean, default=False)
    is_blacklisted = db.Column(db.Boolean, default=False)

    def set_password(self, password):
        self.password = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password, password)

    def can_login(self):
        if self.role == "trekker":
            return True
        elif self.role == "trek_staff":
            return self.is_approved
        elif self.role == "admin":
            return True
        return False


class Trek(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    trek_name = db.Column(db.String(), nullable=False)
    difficulty = db.Column(db.String(20), nullable=False, default="moderate")
    duration_days = db.Column(db.Integer, nullable=False)
    available_slots = db.Column(db.Integer, nullable=False, default=0)
    status = db.Column(db.String(20), nullable=False, default="upcoming")
    start_date = db.Column(db.String(), nullable=True)
    end_date = db.Column(db.String(), nullable=True)
    bookings = db.relationship("Booking", backref="trek")
    staff = db.relationship("StaffProfile", backref="trek")


class StaffProfile(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, unique=True)
    trek_id = db.Column(db.Integer, db.ForeignKey("trek.id"), nullable=True)
    full_name = db.Column(db.String(), nullable=True)
    phone = db.Column(db.String(), nullable=True)
    bio = db.Column(db.String(), nullable=True)


class Booking(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    trek_id = db.Column(db.Integer, db.ForeignKey("trek.id"), nullable=False)
    booking_date = db.Column(db.String(), nullable=False)
    booking_status = db.Column(db.String(20), nullable=False, default="pending")
    payment_status = db.Column(db.String(20), nullable=False, default="unpaid")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)