from flask import Flask, render_template, request, redirect
from database import db
from models import User, Event, Booking
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///bce.db'
app.config['SECRET_KEY'] = 'secret'

db.init_app(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"


# ================= USER LOADER =================
@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


# ================= HOME =================
@app.route('/')
def index():
    events = Event.query.all()
    return render_template('index.html', events=events)


# ================= REGISTER =================
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        existing = User.query.filter_by(username=username).first()
        if existing:
            return "Username already exists!"

        hashed = generate_password_hash(password)
        user = User(username=username, password=hashed)

        db.session.add(user)
        db.session.commit()

        return redirect('/login')

    return render_template('register.html')


# ================= LOGIN =================
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        user = User.query.filter_by(username=username).first()

        if user and check_password_hash(user.password, password):
            login_user(user)
            return redirect('/')

        return "Invalid username or password"

    return render_template('login.html')


# ================= LOGOUT =================
@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect('/')


# ================= EVENT CRUD =================

# CREATE
@app.route('/add_event', methods=['GET', 'POST'])
def add_event():
    if request.method == 'POST':
        name = request.form['name']
        price = float(request.form['price'])
        capacity = int(request.form['capacity'])

        event = Event(name=name, price=price, capacity=capacity)

        db.session.add(event)
        db.session.commit()

        return redirect('/')

    return render_template('add_event.html')


# UPDATE
@app.route('/edit_event/<int:id>', methods=['GET', 'POST'])
def edit_event(id):
    event = Event.query.get(id)

    if not event:
        return "Event not found"

    if request.method == 'POST':
        event.name = request.form['name']
        event.price = float(request.form['price'])
        event.capacity = int(request.form['capacity'])

        db.session.commit()
        return redirect('/')

    return render_template('edit_event.html', e=event)


# DELETE
@app.route('/delete_event/<int:id>')
def delete_event(id):
    event = Event.query.get(id)

    if not event:
        return "Event not found"

    db.session.delete(event)
    db.session.commit()

    return redirect('/')


# ================= BOOKING FLOW (PRO) =================

# STEP 1: SHOW BOOKING PAGE
@app.route('/booking/<int:event_id>')
@login_required
def booking_page(event_id):
    event = Event.query.get(event_id)

    if not event:
        return "Event not found"

    return render_template('booking_detail.html', event=event)


# STEP 2: CONFIRM BOOK
@app.route('/confirm_book/<int:event_id>')
@login_required
def confirm_book(event_id):
    event = Event.query.get(event_id)

    if not event:
        return "Event not found"

    # check full
    count = Booking.query.filter_by(event_id=event_id).count()
    if count >= event.capacity:
        return "Event FULL"

    # check duplicate booking
    existing = Booking.query.filter_by(user_id=current_user.id, event_id=event_id).first()
    if existing:
        return "You already booked this event"

    booking = Booking(user_id=current_user.id, event_id=event_id)
    db.session.add(booking)
    db.session.commit()

    return redirect('/my_bookings')


# VIEW BOOKINGS
@app.route('/my_bookings')
@login_required
def my_bookings():
    bookings = Booking.query.filter_by(user_id=current_user.id).all()
    return render_template('bookings.html', bookings=bookings)


# CANCEL BOOKING
@app.route('/cancel/<int:id>')
@login_required
def cancel(id):
    booking = Booking.query.get(id)

    if not booking:
        return "Booking not found"

    if booking.user_id != current_user.id:
        return "Unauthorized"

    db.session.delete(booking)
    db.session.commit()

    return redirect('/my_bookings')


# ================= INIT SAMPLE DATA =================
@app.route('/init')
def init():
    if Event.query.count() == 0:
        e1 = Event(name="Music Concert", price=50, capacity=5)
        e2 = Event(name="Tech Workshop", price=20, capacity=3)

        db.session.add_all([e1, e2])
        db.session.commit()

    return "Sample data created"


# ================= RUN =================
if __name__ == '__main__':
    with app.app_context():
        db.create_all()

    app.run(debug=True)