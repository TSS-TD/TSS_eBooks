# ========= IMPORTS =========
from flask import Flask, request, redirect, session, render_template_string, send_file, send_from_directory
import sqlite3, os, uuid, io
from werkzeug.utils import secure_filename

from PyPDF2 import PdfReader, PdfWriter
from reportlab.pdfgen import canvas

import razorpay
from PIL import Image, ImageDraw, ImageFont

# ========= APP =========
app = Flask(__name__)
app.secret_key = "secret123"

# ========= LOGIN REQUIRED =========
from functools import wraps

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):

        allowed_routes = [
            '/login',
            '/exit',
            '/books/'
        ]

        for route in allowed_routes:
            if request.path.startswith(route):
                return f(*args, **kwargs)

        if 'user_id' not in session:
            return redirect('/login')

        return f(*args, **kwargs)

    return decorated_function

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, "books")

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

client = razorpay.Client(auth=(
    os.environ.get("RAZOR_KEY"),
    os.environ.get("RAZOR_SECRET")
))

# ========= UI STYLE =========
UI_STYLE = """
<style>

*{
    box-sizing:border-box;
    scroll-behavior:smooth;
}

body{
    margin:0;
    font-family:Arial;
    color:white;
    overflow-x:hidden;

    background:
        radial-gradient(circle at 20% 20%, #3b0a57, transparent 40%),
        radial-gradient(circle at 80% 30%, #0a1a5c, transparent 40%),
        radial-gradient(circle at 50% 80%, #1a0033, transparent 50%),
        linear-gradient(-45deg,#05010f,#0b0033,#12004a,#000000);

    background-size:200% 200%;

    animation:
        bg 12s ease infinite,
        pageEnter 0.7s ease;
}

@keyframes pageEnter{
    from{
        opacity:0;
        transform:translateY(25px) scale(0.98);
        filter:blur(10px);
    }
    to{
        opacity:1;
        transform:translateY(0px) scale(1);
        filter:blur(0px);
    }
}

@keyframes bg{
    0%{background-position:0% 50%}
    50%{background-position:100% 50%}
    100%{background-position:0% 50%}
}

/* ========= STARS ========= */
body::before{
    content:"";
    position:fixed;
    width:100%;
    height:100%;
    top:0;
    left:0;
    z-index:0;
    background:transparent;

    box-shadow:
        20px 30px white,
        120px 80px white,
        200px 150px white,
        300px 250px white,
        400px 100px white,
        500px 300px white,
        650px 200px white,
        800px 400px white,
        900px 120px white,
        1000px 250px white,
        1200px 100px white;

    opacity:0.4;

    animation:twinkle 4s infinite alternate;
}

@keyframes twinkle{
    from{opacity:0.2;}
    to{opacity:0.7;}
}

/* ========= PARTICLES ========= */
#particles-js{
    position:fixed;
    width:100%;
    height:100%;
    top:0;
    left:0;
    z-index:0;
}

body > *{
    position:relative;
    z-index:2;
}

/* ========= HEADINGS ========= */
h1,h2,h3{
    animation:textGlow 2s infinite alternate;
}

@keyframes textGlow{
    from{
        text-shadow:0 0 5px #00e5ff;
    }
    to{
        text-shadow:
            0 0 10px #00e5ff,
            0 0 20px #00e5ff;
    }
}

/* ========= CARDS ========= */
.card{
    background:rgba(255,255,255,0.08);
    backdrop-filter:blur(12px);

    border-radius:18px;

    padding:15px;
    margin:15px;

    border:1px solid rgba(255,255,255,0.1);

    box-shadow:
        0 0 20px rgba(0,0,0,0.3);

    opacity:0;
    transform:translateY(50px);

    animation:cardIn 0.8s ease forwards;

    transition:0.4s;
}

.card:nth-child(1){animation-delay:0.1s;}
.card:nth-child(2){animation-delay:0.2s;}
.card:nth-child(3){animation-delay:0.3s;}
.card:nth-child(4){animation-delay:0.4s;}
.card:nth-child(5){animation-delay:0.5s;}

@keyframes cardIn{
    to{
        opacity:1;
        transform:translateY(0px);
    }
}

.card:hover{
    transform:scale(1.03) translateY(-5px);

    box-shadow:
        0 0 15px #00e5ff,
        0 0 35px rgba(0,229,255,0.5);
}

/* ========= IMAGE ========= */
img{
    border-radius:12px;
    transition:0.5s;
}

img:hover{
    transform:scale(1.05);

    box-shadow:
        0 0 20px rgba(255,255,255,0.5);
}

/* ========= BUTTONS ========= */
a, button{
    position:relative;
    overflow:hidden;

    background:#00e5ff;
    color:black;

    padding:10px 15px;

    border:none;
    border-radius:10px;

    text-decoration:none;

    cursor:pointer;

    transition:0.35s;

    margin:4px;

    display:inline-block;

    font-weight:bold;
}

a:hover, button:hover{
    background:#00bcd4;

    transform:scale(1.08);

    box-shadow:
        0 0 10px #00e5ff,
        0 0 20px #00e5ff,
        0 0 40px rgba(0,229,255,0.5);
}

a:active, button:active{
    transform:scale(0.92);
}

/* ========= RIPPLE ========= */
a::after,
button::after{
    content:"";

    position:absolute;

    width:0;
    height:0;

    background:rgba(255,255,255,0.5);

    border-radius:50%;

    top:50%;
    left:50%;

    transform:translate(-50%,-50%);

    transition:0.6s;
}

a:active::after,
button:active::after{
    width:300px;
    height:300px;
    opacity:0;
}

/* ========= INPUTS ========= */
input, select{
    padding:10px;

    border-radius:8px;

    border:none;

    margin:5px;

    outline:none;

    transition:0.3s;
}

input:focus,
select:focus{
    transform:scale(1.02);

    box-shadow:
        0 0 10px #00e5ff,
        0 0 20px rgba(0,229,255,0.5);
}

/* ========= SCROLLBAR ========= */
::-webkit-scrollbar{
    width:10px;
}

::-webkit-scrollbar-thumb{
    background:#00e5ff;
    border-radius:10px;
}

/* ========= LOADER ========= */
#page-loader{
    position:fixed;

    top:0;
    left:0;

    width:100%;
    height:100%;

    background:#000;

    z-index:99999;

    display:flex;

    align-items:center;
    justify-content:center;

    transition:0.5s;
}

.loader-circle{
    width:90px;
    height:90px;

    border:6px solid rgba(255,255,255,0.1);
    border-top:6px solid #00e5ff;

    border-radius:50%;

    animation:spin 1s linear infinite;
}

@keyframes spin{
    to{
        transform:rotate(360deg);
    }
}

/* ========= FLOATING ========= */
.float{
    animation:float 3s ease-in-out infinite;
}

@keyframes float{
    0%{transform:translateY(0px);}
    50%{transform:translateY(-10px);}
    100%{transform:translateY(0px);}
}

</style>

<div id="page-loader">
    <div class="loader-circle"></div>
</div>

<div id="particles-js"></div>

<script src="https://cdn.jsdelivr.net/particles.js/2.0.0/particles.min.js"></script>

<script>

/* ========= PAGE LOAD ========= */
window.addEventListener("load", function(){

    const loader = document.getElementById("page-loader");

    setTimeout(()=>{

        loader.style.opacity = "0";

        setTimeout(()=>{
            loader.style.display = "none";
        },500);

    },500);

});

/* ========= PAGE SWITCH ========= */
document.addEventListener("DOMContentLoaded", function(){

    document.querySelectorAll("a").forEach(link=>{

        link.addEventListener("click", function(e){

            const href = this.getAttribute("href");

            if(href && !href.startsWith("#")){

                e.preventDefault();

                document.body.style.transition = "0.4s";

                document.body.style.opacity = "0";

                document.body.style.transform = "scale(0.98)";

                setTimeout(()=>{
                    window.location = href;
                },400);

            }

        });

    });

});

/* ========= PARTICLES ========= */
particlesJS("particles-js", {
  "particles": {
    "number": {
        "value": 80
    },

    "color": {
        "value": "#ffffff"
    },

    "shape": {
        "type": "circle"
    },

    "opacity": {
        "value": 0.5
    },

    "size": {
        "value": 3
    },

    "move": {
      "enable": true,
      "speed": 2,
      "direction": "top",
      "straight": true,
      "out_mode": "out"
    }
  }
});

</script>
"""
# ========= DATABASE =========
DB_FILE = "db.sqlite3"

def init_db():

    conn = sqlite3.connect(DB_FILE)

    c = conn.cursor()

    # USERS
    c.execute("""
    CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT,
        phone TEXT,
        email TEXT,
        password TEXT
    )
    """)

    # BOOKS
    c.execute("""
    CREATE TABLE IF NOT EXISTS books(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT,
        description TEXT,
        price INTEGER,
        file TEXT,
        cover TEXT,
        category TEXT
    )
    """)

    # ORDERS
    c.execute("""
    CREATE TABLE IF NOT EXISTS orders(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        book_id INTEGER
    )
    """)

    # COUPONS
    c.execute("""
    CREATE TABLE IF NOT EXISTS coupons(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        code TEXT,
        discount INTEGER
    )
    """)

    # CART
    c.execute("""
    CREATE TABLE IF NOT EXISTS cart(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        book_id INTEGER
    )
    """)

    # CATEGORIES
    c.execute("""
    CREATE TABLE IF NOT EXISTS categories(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT
    )
    """)

    conn.commit()
    conn.close()


def get_db():
    return sqlite3.connect(DB_FILE)


# CREATE DATABASE
init_db()

# ========= FILE ROUTE =========
@app.route('/books/<path:filename>')
def books_files(filename):
    return send_from_directory(UPLOAD_FOLDER, filename)

# ========= WATERMARK =========
def create_watermark(text):
    packet = io.BytesIO()
    c = canvas.Canvas(packet)
    c.setFont("Helvetica", 30)
    c.setFillGray(0.5, 0.3)
    c.drawString(100, 400, text)
    c.save()
    packet.seek(0)
    return PdfReader(packet)
    
    # ========= BEFORE REQUEST =========
@app.before_request
def require_login():

    allowed = [
        'login',
        'static',
        'books_files',
        'admin',
    ]

    if request.endpoint in allowed:
        return

    if 'user_id' not in session:
        return redirect('/login')

# ========= HOME =========
@app.route("/")
def home():

    db = get_db()

    books = db.execute(
        "SELECT * FROM books"
    ).fetchall()

    categories = db.execute(
        "SELECT * FROM categories"
    ).fetchall()

    db.close()

    return render_template_string(UI_STYLE + """

    <h1 style='text-align:center;' class='float'>
        📚Core X eBook Library (by  TSS)📚
    </h1>

    <div style='text-align:center;'>

    {% if session.get('user_id') %}

        <a href='/logout'>Logout</a>

        <a href='/cart'>🛒 Cart</a>

    {% else %}

        <a href='/login'>Login</a>

    {% endif %}

    <a href='/support'>Support</a>

    <a href='/space_popet'>🚀 Space Popet</a>

    <a href='/exit'>Exit</a>

    </div>

    <div style='text-align:center;margin-top:15px;'>

    <form action='/search' method='get'>

        <input type='text' name='q' placeholder='Search books...'>

        <button type='submit'>Search 🔍</button>

    </form>

    </div>

    <div style='text-align:center;margin:15px;'>

        <a href='/'>All</a>

        {% for c in categories %}

            <a href='/category/{{c[1]}}'>{{c[1]}}</a>

        {% endfor %}

    </div>

    <hr>

    {% for b in books %}

    <div class='card'>

        <img src='/books/{{b[5]}}'
        style='width:180px;height:250px;object-fit:cover;'>

        <h2>{{b[1]}}</h2>

        <p>{{b[2]}}</p>

        <p><b>Category:</b> {{b[6]}}</p>

        {% if b[3] == 0 %}

            <b>FREE</b><br><br>

            <a href='/download/{{b[0]}}'>Download</a>

        {% else %}

            <b>₹{{b[3]}}</b><br><br>

            <a href='/add_to_cart/{{b[0]}}'>
                Add To Cart
            </a>

            <a href='/buy/{{b[0]}}'>
                Buy Now
            </a>

        {% endif %}

    </div>

    {% endfor %}

    """, books=books, categories=categories)

# ========= LOGIN =========
# ========= LOGIN =========
@app.route('/login', methods=['GET','POST'])
def login():

    if request.method == 'POST':

        name = request.form.get('name')
        phone = request.form.get('phone')
        email = request.form.get('email')
        password = request.form.get('password')

        db = get_db()

        # CHECK USER EXISTS
        user = db.execute(
            "SELECT * FROM users WHERE phone=?",
            (phone,)
        ).fetchone()

        if not user:

            db.execute(
                """
                INSERT INTO users(username, phone, email, password)
                VALUES(?,?,?,?)
                """,
                (name, phone, email, password)
            )

            db.commit()

            user = db.execute(
                "SELECT * FROM users WHERE phone=?",
                (phone,)
            ).fetchone()

        session['user_id'] = user[0]

        db.close()

        return redirect('/')

    return UI_STYLE + """

    <div class='card'>

    <h2>Login</h2>

    <form method='post'>

        Name:<br>

        <input 
            type='text'
            name='name'
            required
            minlength='3'
            maxlength='30'
            placeholder='Enter Name'
        ><br>

        Phone:<br>

        <input 
            type='tel'
            name='phone'
            pattern='[0-9]{10}'
            maxlength='10'
            required
            placeholder='10 Digit Number'
        ><br>

        Email:<br>

        <input 
            type='email'
            name='email'
            required
            placeholder='Enter Valid Email'
        ><br>

        Password:<br>

        <input 
            type='password'
            name='password'
            required
            minlength='6'
            maxlength='40'
            placeholder='Enter Password'
        ><br><br>

        <button type='submit'>
            Login
        </button>

    </form>

    </div>
    """

# ========= LOGOUT =========
@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')

# ========= SEARCH =========
@app.route('/search')
def search():

    q = request.args.get('q', '')

    db = get_db()

    books = db.execute(
        "SELECT * FROM books WHERE title LIKE ?",
        ('%' + q + '%',)
    ).fetchall()

    db.close()

    return render_template_string(UI_STYLE + """

    <h1>🔍 Search Results</h1>

    <a href='/'>⬅ Back</a>

    {% for b in books %}

    <div class='card'>

        <img src='/books/{{b[5]}}' style='width:180px;height:250px;object-fit:cover;'>

        <h2>{{b[1]}}</h2>

        <p>{{b[2]}}</p>

        <p><b>Category:</b> {{b[6]}}</p>

        {% if b[3] == 0 %}
            <a href='/download/{{b[0]}}'>Download</a>
        {% else %}
            <a href='/add_to_cart/{{b[0]}}'>Add To Cart</a>
            <a href='/buy/{{b[0]}}'>Buy</a>
        {% endif %}

    </div>

    {% endfor %}

    """, books=books)

# ========= CATEGORY =========
@app.route('/category/<name>')
def category(name):

    db = get_db()

    books = db.execute(
        "SELECT * FROM books WHERE category=?",
        (name,)
    ).fetchall()

    db.close()

    return render_template_string(UI_STYLE + """

    <h1>📚 {{name}}</h1>

    <a href='/'>⬅ Back Home</a>

    {% for b in books %}

    <div class='card'>

        <img src='/books/{{b[5]}}' style='width:180px;height:250px;object-fit:cover;'>

        <h2>{{b[1]}}</h2>

        <p>{{b[2]}}</p>

        <p><b>Category:</b> {{b[6]}}</p>

        {% if b[3] == 0 %}
            <a href='/download/{{b[0]}}'>Download</a>
        {% else %}
            <a href='/add_to_cart/{{b[0]}}'>Add To Cart</a>
            <a href='/buy/{{b[0]}}'>Buy</a>
        {% endif %}

    </div>

    {% endfor %}

    """, books=books, name=name)

# ========= DOWNLOAD =========
@app.route('/download/<int:id>')
def download(id):

    db = get_db()

    book = db.execute(
        "SELECT * FROM books WHERE id=?",
        (id,)
    ).fetchone()

    file_path = os.path.join(UPLOAD_FOLDER, book[4])

    return send_file(file_path, as_attachment=True)

# ========= BUY =========
@app.route("/buy/<int:id>", methods=["GET","POST"])
def buy(id):
    if "user_id" not in session:
        return redirect("/login")

    db = get_db()
    book = db.execute("SELECT * FROM books WHERE id=?", (id,)).fetchone()

    price = book[3]
    discount = 0

    if request.method == "POST":
        code = request.form["coupon"]
        c = db.execute("SELECT * FROM coupons WHERE code=?", (code,)).fetchone()
        if c:
            discount = c[2]

    final_price = max(price - discount, 0)
    amount = final_price * 100

    order = client.order.create({
        "amount": amount,
        "currency": "INR"
    })

    return UI_STYLE + f"""
    <div class="card">
    <h2>Pay ₹{final_price}</h2>

    <form method="post">
        Coupon: <input name="coupon">
        <button>Apply</button>
    </form>

    <script src="https://checkout.razorpay.com/v1/checkout.js"></script>
    <button id="pay">Pay</button>

    <script>
    var options = {{
        "key": "YOUR_KEY_ID",
        "amount": "{amount}",
        "order_id": "{order['id']}",
        "handler": function () {{
            window.location = "/success/{id}";
        }}
    }};
    var rzp = new Razorpay(options);

    document.getElementById('pay').onclick = function(e){{
        rzp.open();
        e.preventDefault();
    }}
    </script>
    </div>
    """

# ========= SUCCESS =========
@app.route("/success/<int:id>")
def success(id):
    db = get_db()
    db.execute("INSERT INTO orders(user_id, book_id) VALUES(?,?)",
               (session["user_id"], id))
    db.commit()
    db.close()
    return UI_STYLE + "<div class='card'><h2>Payment Success ✅</h2></div>"

# ========= CART =========
@app.route('/add_to_cart/<int:id>')
def add_to_cart(id):

    if 'user_id' not in session:
        return redirect('/login')

    db = get_db()

    db.execute(
        "INSERT INTO cart(user_id,book_id) VALUES(?,?)",
        (session['user_id'], id)
    )

    db.commit()
    db.close()

    return redirect('/cart')

# ========= REMOVE CART =========
@app.route('/remove_cart/<int:id>')
def remove_cart(id):

    db = get_db()

    db.execute(
        "DELETE FROM cart WHERE id=?",
        (id,)
    )

    db.commit()
    db.close()

    return redirect('/cart')

# ========= CART PAGE =========
@app.route('/cart', methods=['GET','POST'])
def cart():

    if 'user_id' not in session:
        return redirect('/login')

    db = get_db()

    items = db.execute(
        """
        SELECT cart.id, books.*
        FROM cart
        JOIN books ON cart.book_id = books.id
        WHERE cart.user_id=?
        """,
        (session['user_id'],)
    ).fetchall()

    total = sum(i[4] for i in items)

    discount = 0

    if request.method == 'POST':

        code = request.form['coupon']

        c = db.execute(
            "SELECT * FROM coupons WHERE code=?",
            (code,)
        ).fetchone()

        if c:
            discount = c[2]

    final_total = max(total - discount, 0)

    return render_template_string(UI_STYLE + """

    <div class='card'>

    <h1>🛒 Cart</h1>

    {% for i in items %}

        <div class='card'>

            <img src='/books/{{i[6]}}' style='width:120px;height:170px;object-fit:cover;'>

            <h3>{{i[2]}}</h3>

            <p>₹{{i[4]}}</p>

            <a href='/remove_cart/{{i[0]}}'>Remove</a>

        </div>

    {% endfor %}

    <h2>Total: ₹{{total}}</h2>

    <form method='post'>

        <input name='coupon' placeholder='Coupon Code'>

        <button>Apply Coupon</button>

    </form>

    <h2>Final Total: ₹{{final_total}}</h2>

    </div>

    """, items=items, total=total, final_total=final_total)

# ========= SUPPORT =========
@app.route('/support')
def support():
    return UI_STYLE + "<div class='card'><h2>Support</h2><p>Mail: tanmaydwivedi511@gmail.com</p></div>"

# ========= SPACE POPET =========
@app.route("/space_popet")
def space_popet():
    return """
<style>
body {
    margin:0;
    font-family: Arial;
    color:white;

    /* 🌌 GALAXY BACKGROUND */
    background: radial-gradient(circle at 20% 20%, #3b0a57, transparent 40%),
                radial-gradient(circle at 80% 30%, #0a1a5c, transparent 40%),
                radial-gradient(circle at 50% 80%, #1a0033, transparent 50%),
                linear-gradient(-45deg,#05010f,#0b0033,#12004a,#000000);
    background-size: 200% 200%;
    animation: bg 12s ease infinite;
}

/* moving galaxy glow */
@keyframes bg {
    0% {background-position:0% 50%}
    50% {background-position:100% 50%}
    100% {background-position:0% 50%}
}

/* ⭐ STAR LAYER */
body::before {
    content:"";
    position:fixed;
    width:100%;
    height:100%;
    top:0;
    left:0;
    z-index:0;
    background: transparent;
    box-shadow:
        20px 30px white,
        120px 80px white,
        200px 150px white,
        300px 250px white,
        400px 100px white,
        500px 300px white,
        650px 200px white,
        800px 400px white,
        900px 120px white;
    opacity:0.4;
    animation: twinkle 4s infinite alternate;
}

@keyframes twinkle {
    from {opacity:0.2;}
    to {opacity:0.6;}
}

#particles-js{
    position:fixed;
    width:100%;
    height:100%;
    top:0;
    left:0;
    z-index:0;
}

body > * {
    position: relative;
    z-index: 2;
}

button {
    background:#00e5ff;
    color:black;
    padding:8px 12px;
    border:none;
    border-radius:8px;
    cursor:pointer;
}
</style>

<div id="particles-js"></div>

<button id="startBtn" style="position:fixed;top:15px;left:15px;z-index:999;">
Start
</button>

<div id="panel" style="
position:fixed;
top:60px;
left:15px;
z-index:999;
background:rgba(0,0,0,0.4);
padding:10px;
border-radius:10px;
">
Clicks: 0<br>
Time: 0s
</div>

<div id="particleCount" style="
position:fixed;
top:10px;
right:10px;
z-index:999;
background:rgba(0,0,0,0.4);
padding:8px 12px;
border-radius:10px;
font-size:14px;
">
Particles: 0
</div>

<script src="https://cdn.jsdelivr.net/particles.js/2.0.0/particles.min.js"></script>

<script>
particlesJS("particles-js", {
  "particles": {
    "number": {"value": 70},
    "color": {"value": "#ffffff"},
    "shape": {"type": "circle"},
    "opacity": {"value": 0.5},
    "size": {"value": 3},
    "move": {
      "enable": true,
      "speed": 2,
      "direction": "none",
      "random": true,
      "straight": false,
      "out_mode": "out"
    }
  },
  "interactivity": {
    "events": {
      "onhover": {"enable": true, "mode": "repulse"}
    }
  }
});

window.onload = function(){

let running = false;
let clicks = 0;
let time = 0;

const btn = document.getElementById("startBtn");
const panel = document.getElementById("panel");

btn.onclick = function(e){
    e.stopPropagation();

    running = true;
    clicks = 0;
    time = 0;
    update();

    setInterval(() => {
        if(running){
            time++;
            update();
        }
    }, 1000);
};

document.body.onclick = function(e){
    if(running && e.target.id !== "startBtn"){
        clicks++;
        update();
    }
};

function update(){
    panel.innerHTML = "Clicks: " + clicks + "<br>Time: " + time + "s";
}

// particle counter
setInterval(() => {
    try {
        let count = window.pJSDom[0].pJS.particles.array.length;
        document.getElementById("particleCount").innerText = "Particles: " + count;
    } catch(e){}
}, 200);

};
</script>
"""

# ========= ADMIN LOGIN =========
@app.route('/exit', methods=['GET','POST'])
def admin():

    if request.method == 'POST':

        if request.form['u'] == 'TANMAY@511' and request.form['p'] == 'TANMAY@511':
            session['exit'] = True
            return redirect('/admin_panel')

    return UI_STYLE + """

    <div class='card'>

    <form method='post'>

        User:<input name='u'><br>
        Pass:<input name='p'><br>

        <button>Login</button>

    </form>

    </div>
    """

# ========= ADMIN PANEL =========
@app.route('/admin_panel')
def admin_panel():

    if 'exit' not in session:
        return redirect('/exit')

    db = get_db()

    books = db.execute("SELECT * FROM books").fetchall()

    categories = db.execute(
        "SELECT * FROM categories"
    ).fetchall()

    return render_template_string(UI_STYLE + """

    <div class='card'>

    <h1>Admin Panel</h1>
    
    <a href='/users'>
    👥 Users
</a>

    <h2>Upload Book</h2>

    <form action='/upload' method='post' enctype='multipart/form-data'>

        Title:<input name='title'><br>

        Desc:<input name='desc'><br>

        Price:<input name='price'><br>

        Category:

        <select name='category'>

            {% for c in categories %}
                <option value='{{c[1]}}'>{{c[1]}}</option>
            {% endfor %}

        </select><br>

        PDF File:<input type='file' name='file'><br>

        Cover Image:<input type='file' name='cover'><br>

        <button>Upload</button>

    </form>

    <hr>

    <h2>Add Category</h2>

    <form action='/add_category' method='post'>

        <input name='name' placeholder='Category Name'>

        <button>Add Category</button>

    </form>

    <h2>Categories</h2>

    {% for c in categories %}

        <div class='card'>
            {{c[1]}}
            <a href='/delete_category/{{c[0]}}'>Delete</a>
        </div>

    {% endfor %}

    <hr>

    <h2>Books</h2>

    {% for b in books %}

        <div class='card'>

            <img src='/books/{{b[5]}}' style='width:100px;'>

            <h3>{{b[1]}}</h3>

            <p>{{b[6]}}</p>

            <a href='/delete/{{b[0]}}'>Delete</a>

        </div>

    {% endfor %}

    <hr>

    <h2>Create Coupon</h2>

    <form action='/coupon' method='post'>

        Code:<input name='code'>

        Discount:<input name='discount'>

        <button>Create</button>

    </form>

    </div>

    """, books=books, categories=categories)
    
    # ========= USERS =========
@app.route('/users')
def users():

    if 'exit' not in session:
        return redirect('/exit')

    db = get_db()

    users = db.execute(
        "SELECT * FROM users ORDER BY id DESC"
    ).fetchall()

    db.close()

    return render_template_string(UI_STYLE + """

    <div class='card'>

        <h1>👥 Users</h1>

        <a href='/admin_panel'>
            ⬅ Back
        </a>

        <hr>

        {% for u in users %}

            <div class='card'>

                <h2>{{u[1]}}</h2>

                <p>
                    📞 {{u[2]}}
                </p>
                
                <p>
                    📧 {{u[3]}}
                </p>

                <p>
                    {{u[4]}}
                </p>
                
                <a href='/delete_user/{{u[0]}}'>
    ❌ Remove User
</a>

                <p>
                    🆔 User ID: {{u[0]}}
                </p>

            </div>

        {% endfor %}

    </div>

    """, users=users)

# ========= ADD CATEGORY =========
@app.route('/add_category', methods=['POST'])
def add_category():

    db = get_db()

    db.execute(
        "INSERT INTO categories(name) VALUES(?)",
        (request.form['name'],)
    )

    db.commit()
    db.close()

    return redirect('/admin_panel')

# ========= DELETE CATEGORY =========
@app.route('/delete_category/<int:id>')
def delete_category(id):

    db = get_db()

    db.execute(
        "DELETE FROM categories WHERE id=?",
        (id,)
    )

    db.commit()
    db.close()

    return redirect('/admin_panel')

# ========= UPLOAD =========
@app.route('/upload', methods=['POST'])
def upload():

    pdf = request.files['file']
    cover = request.files['cover']

    pdf_name = str(uuid.uuid4()) + '_' + secure_filename(pdf.filename)
    cover_name = str(uuid.uuid4()) + '_' + secure_filename(cover.filename)

    pdf.save(os.path.join(UPLOAD_FOLDER, pdf_name))
    cover.save(os.path.join(UPLOAD_FOLDER, cover_name))

    db = get_db()

    db.execute(
        """
        INSERT INTO books(title,description,price,file,cover,category)
        VALUES(?,?,?,?,?,?)
        """,
        (
            request.form['title'],
            request.form['desc'],
            request.form['price'],
            pdf_name,
            cover_name,
            request.form['category']
        )
    )

    db.commit()
    db.close()

    return redirect('/admin_panel')

# ========= DELETE BOOK =========
@app.route('/delete/<int:id>')
def delete(id):

    db = get_db()

    db.execute(
        "DELETE FROM books WHERE id=?",
        (id,)
    )

    db.commit()
    db.close()

    return redirect('/admin_panel')

# ========= COUPON =========
@app.route('/coupon', methods=['POST'])
def coupon():

    db = get_db()

    db.execute(
        "INSERT INTO coupons(code,discount) VALUES(?,?)",
        (request.form['code'], request.form['discount'])
    )

    db.commit()
    db.close()

    return redirect('/admin_panel')
    
    # ========= DELETE USER =========
@app.route('/delete_user/<int:id>')
def delete_user(id):

    if 'exit' not in session:
        return redirect('/exit')

    db = get_db()

    db.execute(
        "DELETE FROM users WHERE id=?",
        (id,)
    )

    db.execute(
        "DELETE FROM cart WHERE user_id=?",
        (id,)
    )

    db.execute(
        "DELETE FROM orders WHERE user_id=?",
        (id,)
    )

    db.commit()
    db.close()

    return redirect('/users')
    
    
 
