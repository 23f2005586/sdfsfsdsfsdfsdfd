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
            if user.role=="trek_staff" and not user.is_approved:
                flash("Your account is pending approval. Please wait for admin approval.", "warning")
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


@app.route("/logout")
def logout():

    session.clear()   

    flash("You have been logged out successfully.", "success")

    return redirect(url_for("index"))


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
        "admin/admin_dashboard.html",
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

    trek_staff = {}
    for trek in treks:
        trek_staff[trek.id] = "Not Assigned"
        for booking in trek.bookings:
            if booking.user.role == "trek_staff":
                trek_staff[trek.id] = booking.user.username

    return render_template(
        "admin/manage_treks.html",
        treks=treks,
        trek_staff=trek_staff
    )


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
            end_date=request.form.get("end_date"),
        )

        db.session.add(trek)
        db.session.commit()

        staff_id = request.form.get("staff_id")
        if staff_id:
            booking = Booking(
                user_id=staff_id,
                trek_id=trek.id,
                booking_date=trek.start_date or "",
                booking_status="assigned",
                payment_status="paid"
            )
            db.session.add(booking)
            db.session.commit()

        return redirect(url_for("manage_treks"))

    staffs = User.query.filter_by(role="trek_staff", is_approved=True).all()

    return render_template(
        "admin/trek_form.html",
        trek=None,
        staffs=staffs,
        assigned_staff_id=None
    )


@app.route("/edit_trek/<int:id>", methods=["GET", "POST"])
def edit_trek(id):

    trek = Trek.query.get_or_404(id)
    staffs = User.query.filter_by(role="trek_staff", is_approved=True).all()

    if request.method == "POST":

        trek.trek_name = request.form.get("trek_name")
        trek.difficulty = request.form.get("difficulty")
        trek.duration_days = request.form.get("duration_days")
        trek.available_slots = request.form.get("available_slots")
        trek.status = request.form.get("status")
        trek.start_date = request.form.get("start_date")
        trek.end_date = request.form.get("end_date")

        # remove old staff booking for this trek
        old_bookings = Booking.query.filter_by(trek_id=trek.id).all()
        for booking in old_bookings:
            if booking.user.role == "trek_staff":
                db.session.delete(booking)

        staff_id = request.form.get("staff_id")
        if staff_id:
            booking = Booking(
                user_id=staff_id,
                trek_id=trek.id,
                booking_date=trek.start_date or "",
                booking_status="assigned",
                payment_status="paid"
            )
            db.session.add(booking)

        db.session.commit()
        return redirect(url_for("manage_treks"))

    assigned_staff_id = None
    bookings = Booking.query.filter_by(trek_id=trek.id).all()
    for booking in bookings:
        if booking.user.role == "trek_staff":
            assigned_staff_id = booking.user_id
            break

    return render_template(
        "admin/trek_form.html",
        trek=trek,
        staffs=staffs,
        assigned_staff_id=assigned_staff_id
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
        "admin/manage_staff.html",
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
    staff.is_approved= False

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
        "admin/manage_users.html",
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


@app.route("/booking_history")
def booking_history():
    if "user_id" not in session and session.get("role")!="Admin":
        flash("Access denied" , "danger")
        return redirect(url_for("login"))

    bookings = Booking.query.all()

    trek_staff = {}
    for booking in bookings:
        trek_staff[booking.trek_id] = "Not Assigned"
        for b in booking.trek.bookings:
            if b.user.role == "trek_staff":
                trek_staff[booking.trek_id] = b.user.username

    return render_template(
        "admin/booking_history.html",
        bookings=bookings,
        trek_staff=trek_staff
    )
    



@app.route("/trekker_dashboard")
def trekker_dashboard():
    if "user_id" not in session or session.get("role") != "trekker":
        flash("Access denied", "danger")
        return redirect(url_for("login"))
    return render_template("trekker_dashboard.html")

##trek_staff routes
@app.route("/trek_staff_dashboard")
def trek_staff_dashboard():

    if "user_id" not in session or session.get("role") != "trek_staff":
        flash("Access denied", "danger")
        return redirect(url_for("login"))

    booking = Booking.query.filter_by(user_id=session["user_id"]).first()

    assigned_trek = None
    if booking:
        assigned_trek = Trek.query.get(booking.trek_id)

    total_participants = 0
    available_slots = 0

    if assigned_trek:
        # count trekker bookings only
        trek_bookings = Booking.query.filter_by(trek_id=assigned_trek.id).all()
        for b in trek_bookings:
            if b.user.role == "trekker":
                total_participants += 1
        available_slots = assigned_trek.available_slots

    return render_template(
        "staff/trek_staff_dashboard.html",
        assigned_trek=assigned_trek,
        total_participants=total_participants,
        available_slots=available_slots
    )
@app.route("/manage_trek/<int:trek_id>", methods=["GET", "POST"])

def manage_trek(trek_id):

    trek = Trek.query.get_or_404(trek_id)

    if request.method == "POST":

        trek.status = request.form.get("status")
        trek.available_slots = request.form.get("available_slots")

        db.session.commit()

        flash("Trek updated successfully.", "success")
        return redirect(url_for("trek_staff_dashboard"))

    return render_template(
        "staff/manage_trek.html",
        trek=trek
    )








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