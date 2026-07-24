from flask import Flask, redirect, session, url_for, render_template, request, flash
from database import db
from models import *

app = Flask(__name__)

app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///Trakking.db"
app.config["SECRET_KEY"] = "your_secret_key"

db.init_app(app)



@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form.get("email")
        password = request.form.get("password")

        user = User.query.filter_by(email=email).first()

        if user and user.check_password(password) and user.can_login():
            if user.is_blacklisted:
                flash("Your account has been blacklisted. Please contact support.", "danger")
                return redirect(url_for("login"))

            session["user_id"] = user.id
            session["username"] = user.username
            session["role"] = user.role

            flash("Login successful", "success")

            if user.role == "admin":
                return redirect(url_for("admin_dashboard"))

            elif user.role == "trekker":
                return redirect(url_for("trekker_dashboard"))

            else:
                return redirect(url_for("trek_staff_dashboard"))

        flash("Invalid email or password", "danger")
        return redirect(url_for("login"))

    return render_template("login.html")


@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        username = request.form.get("username")
        email = request.form.get("email")
        password = request.form.get("password")
        role = request.form.get("role")

        existing_user = User.query.filter_by(email=email).first()

        if existing_user:
            flash("Email already exists", "danger")
            return redirect(url_for("register"))

        user = User(
            username=username,
            email=email,
            role=role
        )

        user.set_password(password)

        db.session.add(user)
        db.session.commit()

        flash("Registration successful", "success")
        return redirect(url_for("login"))

    return render_template("register.html")


@app.route("/admin_dashboard")
def admin_dashboard():
    if "user_id" not in session or session.get("role") != "admin":
        flash("Access denied", "danger")
        return redirect(url_for("login"))
    total_treks = Trek.query.count()

    total_bookings = Booking.query.count()

    total_users = User.query.filter_by(role="trekker").count()

    total_staff = User.query.filter_by(role="trek_staff").count()

    recent_bookings = Booking.query.order_by(
        Booking.created_at.desc()
    ).limit(5).all()

    return render_template(
        "admin_dashboard.html",
        total_treks=total_treks,
        total_bookings=total_bookings,
        total_users=total_users,
        total_staff=total_staff,
        recent_bookings=recent_bookings
    )
 #start all the routes for managing treks
@app.route("/manage_treks")
def manage_treks():

    if "user_id" not in session or session.get("role") != "admin":
        flash("Access denied", "danger")
        return redirect(url_for("login"))

    treks = Trek.query.all()

    return render_template("manage_treks.html", treks=treks)


@app.route("/add_trek", methods=["GET", "POST"])
def add_trek():

    if request.method == "POST":

        trek = Trek(
            trek_name=request.form.get("trek_name"),
            difficulty=request.form.get("difficulty"),
            duration_days=request.form.get("duration_days"),
            available_slots=request.form.get("available_slots"),
            status=request.form.get("status"),
            start_date=request.form.get("start_date"),
            end_date=request.form.get("end_date")
        )

        db.session.add(trek)
        db.session.commit()

        return redirect(url_for("manage_treks"))

    return render_template("trek_form.html")


@app.route("/edit_trek/<int:id>", methods=["GET", "POST"])
def edit_trek(id):

    trek = Trek.query.get_or_404(id)


    if request.method == "POST":

        trek.trek_name = request.form.get("trek_name")
        trek.difficulty = request.form.get("difficulty")
        trek.duration_days = request.form.get("duration_days")
        trek.available_slots = request.form.get("available_slots")
        trek.status = request.form.get("status")
        trek.start_date = request.form.get("start_date")
        trek.end_date = request.form.get("end_date")

        db.session.commit()

        return redirect(url_for("manage_treks"))

    return render_template(
        "trek_form.html",
        trek=trek
    )

@app.route("/delete_trek/<int:id>")
def delete_trek(id):

    trek = Trek.query.get_or_404(id)

    db.session.delete(trek)

    db.session.commit()

    flash("Trek deleted successfully")

    return redirect(url_for("manage_treks"))

#End of all the routes for managing treks


#start all the routes for managing staff

@app.route("/manage_staff")
def manage_staff():

    if "user_id" not in session or session.get("role") != "admin":
        flash("Access denied", "danger")
        return redirect(url_for("login"))

    staff = User.query.filter_by(role="trek_staff").all()

    return render_template(
        "manage_staff.html",
        staff=staff
    )

@app.route("/approve_staff/<int:id>")
def approve_staff(id):

    staff = User.query.get_or_404(id)

    staff.is_approved = True

    db.session.commit()

    flash("Staff Approved Successfully")

    return redirect(url_for("manage_staff"))

@app.route("/remove_staff/<int:id>")
def remove_staff(id):

    staff = User.query.get_or_404(id)

    db.session.delete(staff)

    db.session.commit()

    flash("Staff Removed Successfully")

    return redirect(url_for("manage_staff"))

@app.route("/blacklist_staff/<int:id>")
def blacklist_staff(id):

    staff = User.query.get_or_404(id)

    staff.is_blacklisted = True

    db.session.commit()

    flash("Staff Blacklisted Successfully")

    return redirect(url_for("manage_staff"))

@app.route("/reject_staff/<int:id>")
def reject_staff(id):

    staff = User.query.get_or_404(id)

    
    staff.is_approved = False

    db.session.commit()

    flash("Staff request rejected successfully.")

    return redirect(url_for("manage_staff"))

#end of all the routes for managing staff


#start all the routes for managing users

@app.route("/manage_users")
def manage_users():

    users = User.query.filter_by(role="trekker").all()

    return render_template(
        "manage_users.html",
        users=users
    )


@app.route("/remove_user/<int:id>")
def remove_user(id):

    user = User.query.get_or_404(id)

    db.session.delete(user)

    db.session.commit()

    flash("User removed successfully.")

    return redirect(url_for("manage_users"))

@app.route("/blacklist_user/<int:id>")
def blacklist_user(id):

    user = User.query.get_or_404(id)

    user.is_blacklisted = True

    db.session.commit()

    flash("User blacklisted successfully.")

    return redirect(url_for("manage_users"))



@app.route("/trekker_dashboard")
def trekker_dashboard():
    if "user_id" not in session or session.get("role") != "trekker":
        flash("Access denied", "danger")
        return redirect(url_for("login"))
    return render_template("trekker_dashboard.html")


@app.route("/trek_staff_dashboard")
def trek_staff_dashboard():
    if "user_id" not in session or session.get("role") != "trek_staff":
        flash("Access denied", "danger")
        return redirect(url_for("login"))
    return render_template("trek_staff_dashboard.html")

@app.route("/")
def index():
    return render_template("index.html")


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