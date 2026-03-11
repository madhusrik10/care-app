import json
import random, string
import sqlite3
from datetime import datetime, timedelta
from flask_mail import Mail, Message
from flask import Flask, render_template, request, redirect, url_for, session, make_response, jsonify
import psycopg2

app = Flask(__name__, template_folder='templates')

# DATABASE = 'care_app.db'
app.secret_key = 'your_secret_key'
secret_cookie = {}
admin_secret = {}

# Configure Flask-Mail for Gmail
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 465
app.config['MAIL_USE_TLS'] = False
app.config['MAIL_USE_SSL'] = True
app.config['MAIL_USERNAME'] = 'careapptest001@gmail.com'
app.config['MAIL_PASSWORD'] = 'yirs kyxl fecv vuvz'

mail = Mail(app)

# Local DB

DB_USERNAME = "postgres"
DB_PASSWORD = "1234"
DB_HOST = "localhost"
DB_PORT = 5432  # PostgreSQL default port
DB_NAME = "postgres"

db_params = {
    'dbname': DB_NAME,
    'user': DB_USERNAME,
    'password': DB_PASSWORD,
    'host': DB_HOST,
    'port': DB_PORT
}


# Function to create a database table for user registration if it doesn't exist
def create_table():
    conn = psycopg2.connect(**db_params)
    cursor = conn.cursor()

    # Define SQL statements for table creation
    create_customer_users_table = """
    CREATE TABLE IF NOT EXISTS customer_users (
        id SERIAL PRIMARY KEY,
        username TEXT UNIQUE NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        locality TEXT NOT NULL,
        aid_number TEXT UNIQUE NOT NULL,
        pan_number TEXT UNIQUE NOT NULL,
        mobile_number TEXT UNIQUE NOT NULL
    );
    """

    create_caretaker_users_table = """
    CREATE TABLE IF NOT EXISTS caretaker_users (
        id SERIAL PRIMARY KEY,
        username TEXT UNIQUE NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        locality TEXT NOT NULL,
        aid_number TEXT UNIQUE NOT NULL,
        pan_number TEXT UNIQUE NOT NULL,
        mobile_number TEXT UNIQUE NOT NULL,
        name TEXT NOT NULL,
        work_experience TEXT NOT NULL,
        time_availability TEXT NOT NULL,
        salary_package TEXT NOT NULL,
        gender TEXT NOT NULL
    );
    """

    create_caregivers_request_table = """
    CREATE TABLE IF NOT EXISTS caregivers_request (
        request_id SERIAL PRIMARY KEY,
        customer_id TEXT,
        care_date TEXT,
        caregiving_location TEXT,
        caregiver_selection TEXT,
        caregiver_salary TEXT,
        contact_number TEXT,
        request_status TEXT,
        carer_id TEXT,
        care_role TEXT
    );
    """

    create_cookie_collector = """
        CREATE TABLE IF NOT EXISTS cookie_collector (
            id SERIAL PRIMARY KEY,
            username TEXT,
            email TEXT,
            secret_cookie TEXT
        );
        """

    create_reset_password = """
        CREATE TABLE IF NOT EXISTS reset_password (
            id SERIAL PRIMARY KEY,
            email_id TEXT NOT NULL,
            pass_keys TEXT
        );
    """

    # Execute the SQL statements
    cursor.execute(create_customer_users_table)
    cursor.execute(create_caretaker_users_table)
    cursor.execute(create_caregivers_request_table)
    cursor.execute(create_cookie_collector)
    cursor.execute(create_reset_password)

    # Commit the changes and close the connection
    conn.commit()
    conn.close()


def check_cookie(cookie_val):
    conn = psycopg2.connect(**db_params)
    # Create a cursor object
    c = conn.cursor()
    sql_query = f"SELECT * FROM cookie_collector WHERE secret_cookie = '{cookie_val}'"
    c.execute(sql_query)
    data = c.fetchone()
    c.close()
    conn.close()
    return data


@app.route("/", methods=["GET"])
def home():
    cookie_secret = request.cookies.get("_secret_cookie")
    if cookie_secret or cookie_secret not in [None, '']:
        return render_template("home.html", login="loggedIn")
    return render_template("home.html", login=None)


@app.route('/login', methods=['GET', 'POST'])
def login():
    global secret_cookie
    if request.method == 'POST' and not request.cookies.get("_secret_cookie"):
        login_email = request.form['loginEmail']
        login_password = request.form['loginPassword']

        conn = psycopg2.connect(**db_params)
        c = conn.cursor()
        c.execute(f"SELECT * FROM caretaker_users WHERE email='{login_email}' and password='{login_password}'")
        user = c.fetchone()
        if not user:
            c.execute(f"SELECT * FROM customer_users WHERE email='{login_email}' and password='{login_password}'")
            user = c.fetchone()

        if not user or user[3] != login_password:
            error = 'Invalid username or password.'
            conn.close()
            response = make_response(render_template("new_login_page.html", error=error))
            # response.headers['Cache-Control'] = 'no-store, must-revalidate'
            return response

        # Set some session variable to indicate the user is logged in
        # You may implement a more robust authentication mechanism in a real-world application
        # For demonstration purposes, we'll just use a simple session variable.
        response = make_response(redirect(url_for('dashboard')))  # Redirect to the dashboard URL
        # session['username'] = user[1]
        expiration_time = datetime.now() + timedelta(seconds=100000)

        # Convert it to a Unix timestamp
        expires = expiration_time.timestamp()
        response.set_cookie('loggedIn', 'true')
        a = ""
        for i in range(10):
            a += random.SystemRandom().choice(string.ascii_uppercase + string.digits)
        secret_code = "".join(random.sample([*a], len([*a])))
        secret_cookie[secret_code] = login_email
        sql_val = (user[1], login_email, secret_code)
        if user:
            sql_query = """INSERT INTO cookie_collector (username, email, secret_cookie)
                    VALUES (%s, %s, %s)"""
            c.execute(sql_query, sql_val)
            conn.commit()
            conn.close()
        response.set_cookie('_secret_cookie', secret_code)
        # response.headers['Cache-Control'] = 'no-store, must-revalidate'
        return response
    if request.cookies.get("_secret_cookie") != '' and request.cookies.get('loggedIn') == 'true':
        return redirect(url_for('dashboard'))
    if request.cookies.get('loggedIn') == "true" and request.cookies.get("_secret_cookie") == '':
        return redirect(url_for('logout'))
    return render_template("new_login_page.html", error=None)


@app.route('/customer_registration', methods=['GET', 'POST'])
def customer_registration():
    msg = None
    if request.method == 'POST':
        # Save user details to the database
        conn = psycopg2.connect(**db_params)
        # Create a cursor object
        cursor = conn.cursor()
        # Get the user inputs from the form
        username = request.form['username']
        password = request.form['password']
        confirm_password = request.form['confirm_password']
        locality = request.form['locality']
        aid_number = request.form['aid_number']
        pan_number = request.form['pan_number']
        mobile_number = request.form['mobile_number']
        email = request.form['email']

        # Here, you can add your validation logic to check for valid inputs
        # and handle errors if necessary.

        # For this simple example, let's just print the data to the console
        print("Username:", username)
        print("Password:", password)
        print("Confirm Password:", confirm_password)
        print("Locality:", locality)
        print("AID Number:", aid_number)
        print("PAN Number:", pan_number)
        print("Mobile Number:", mobile_number)
        print("Email Address:", email)

        # Save user details to the database
        try:
            search_query = f"""SELECT * FROM caretaker_users WHERE email like '{email}'"""
            cursor.execute(search_query)
            search_val = cursor.fetchone()
            if not search_val:
                search_query = f"""SELECT * FROM caretaker_users WHERE aid_number like '{aid_number}'"""
                cursor.execute(search_query, aid_number)
                search_val = cursor.fetchone()
            if not search_val:
                search_query = f"""SELECT * FROM caretaker_users WHERE pan_number like '{pan_number}'"""
                cursor.execute(search_query, pan_number)
                search_val = cursor.fetchone()
            if not search_val:
                search_query = f"""SELECT * FROM caretaker_users WHERE mobile_number like '{mobile_number}'"""
                cursor.execute(search_query, mobile_number)
                search_val = cursor.fetchone()
            if not search_val:
                msg = "Kindly fill valid details"
                sql_query = """
                    INSERT INTO customer_users (username, email, password, locality, aid_number, pan_number, mobile_number)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                """
                # Define the values to be inserted
                values = (username, email, password, locality.upper(), aid_number, pan_number, mobile_number)
                # Execute the SQL query
                cursor.execute(sql_query, values)
                conn.commit()
                msg = "Account Created Successfully"
            else:
                msg = "Details Already exists"
        except Exception:
            pass
        cursor.close()
        conn.close()
    return render_template('customer_registration.html', msg=msg)


@app.route('/caretaker_registration', methods=['GET', 'POST'])
def caretaker_registration():
    msg = None
    if request.method == 'POST':
        # Save user details to the database
        conn = psycopg2.connect(**db_params)
        # Create a cursor object
        cursor = conn.cursor()
        # Get the user inputs from the form
        username = request.form['username']
        password = request.form['password']
        confirm_password = request.form['confirm_password']
        locality = request.form['locality']
        aid_number = request.form['aid_number']
        pan_number = request.form['pan_number']
        mobile_number = request.form['mobile_number']
        email = request.form['email']
        name = request.form['name']
        yrs = request.form['work_experience_yrs']
        mnt = request.form['work_experience_mnt']
        work_experience = f"Years: {yrs} Month: {mnt}"
        # specialization = request.form['specialization']
        time_availability = request.form['time_availability']
        salary_package = request.form['salary_package']
        gender = request.form['gender']

        # Here, you can add your validation logic to check for valid inputs
        # and handle errors if necessary.

        # For this simple example, let's just print the data to the console
        print("Username:", username)
        print("Password:", password)
        print("Confirm Password:", confirm_password)
        print("Locality:", locality)
        print("AID Number:", aid_number)
        print("PAN Number:", pan_number)
        print("Mobile Number:", mobile_number)
        print("Email Address:", email)
        print("Name:", name)
        print("Work Experience:", work_experience)
        # print("Specialization:", specialization)
        print("Time Availability:", time_availability)
        print("Salary Package:", salary_package)
        print("gender:", gender)
        try:
            search_query = f"""SELECT * FROM customer_users WHERE email like '{email}'"""
            cursor.execute(search_query)
            search_val = cursor.fetchone()
            if not search_val:
                search_query = f"""SELECT * FROM customer_users WHERE aid_number like '{aid_number}'"""
                cursor.execute(search_query, aid_number)
                search_val = cursor.fetchone()
            if not search_val:
                search_query = f"""SELECT * FROM customer_users WHERE pan_number like '{pan_number}'"""
                cursor.execute(search_query, pan_number)
                search_val = cursor.fetchone()
            if not search_val:
                search_query = f"""SELECT * FROM customer_users WHERE mobile_number like '{mobile_number}'"""
                cursor.execute(search_query, mobile_number)
                search_val = cursor.fetchone()
            if not search_val:
                msg = "Kindly fill valid details"

                sql_query = """
                    INSERT INTO caretaker_users (username, email, password, locality, aid_number, pan_number, mobile_number, name, work_experience, time_availability, salary_package, gender)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """

                # Define the values to be inserted
                values = (username, email, password, locality.upper(), aid_number, pan_number, mobile_number, name,
                          work_experience, time_availability, salary_package, gender)

                # Execute the SQL query
                cursor.execute(sql_query, values)

                # Commit the transaction to make the changes permanent
                conn.commit()
                msg = "Account Created Successfully"
            else:
                msg = "Details already exists"
        except Exception:
            pass
        # Close the cursor and the database connection
        cursor.close()
        conn.close()
    return render_template('caretaker_registration.html', msg=msg)


@app.route('/dashboard', methods=["GET", "POST"])
def dashboard():
    # Check if the user is logged in
    cookie_secret = request.cookies.get("_secret_cookie")
    if not cookie_secret or cookie_secret == '':
        return redirect(url_for('login'))
    # if secret_cookie.get(cookie_secret) or check_cookie(cookie_secret):
    data = check_cookie(cookie_secret)
    if data:
        # user = secret_cookie.get(request.cookies.get("_secret_cookie"))
        user = data[2]
        # Retrieve the logged-in user's details from the database
        conn = psycopg2.connect(**db_params)
        c = conn.cursor()
        c.execute(f"SELECT * FROM customer_users WHERE email='{user}'")
        user_fetch = c.fetchone()
        user_type = None
        c.execute("SELECT DISTINCT locality FROM caretaker_users UNION SELECT DISTINCT locality FROM customer_users")
        all_locations = c.fetchall()
        c.execute("SELECT DISTINCT locality FROM caretaker_users")
        locations = c.fetchall()
        caretakers_details = []
        care_requests = []
        customer_req_requested = []
        customer_req_approved = []
        customer_req_declined = []
        caretaker_approved_req = []
        caretaker_declined_req = []
        if user_fetch:
            user_type = "customer"
            c.execute(
                "SELECT id, locality, name, work_experience, time_availability, salary_package, gender FROM caretaker_users")
            caretakers_details = c.fetchall()
            caretakers_details = json.dumps(
                [{'name': name, 'location': locality, 'id': care_id, 'work_experience': w_exp,
                  'time_availability': ava_time, 'salary_package': sal, 'gender': gender}
                 for care_id, locality, name, w_exp, ava_time, sal, gender in caretakers_details])
            c.execute(
                f"SELECT * FROM caregivers_request WHERE customer_id = '{secret_cookie.get(cookie_secret)}' AND request_status = 'REQUESTED'")
            customer_req_requested = c.fetchall()
            c.execute(
                f"SELECT * FROM caregivers_request WHERE customer_id = '{secret_cookie.get(cookie_secret)}' AND request_status = 'APPROVED'")
            customer_req_approved = c.fetchall()
            c.execute(
                f"SELECT * FROM caregivers_request WHERE customer_id = '{secret_cookie.get(cookie_secret)}' AND request_status = 'DECLINED'")
            customer_req_declined = c.fetchall()
        conn.close()
        if not user_fetch:
            conn = psycopg2.connect(**db_params)
            c = conn.cursor()
            c.execute(f"SELECT * FROM caretaker_users WHERE email='{user}'")
            user_fetch = c.fetchone()
            c.execute(
                f"SELECT * FROM caregivers_request WHERE caregiver_selection = '{user_fetch[8]}' AND carer_id = '{user_fetch[0]}' AND request_status ='REQUESTED'")
            care_requests = c.fetchall()
            c.execute(
                f"SELECT * FROM caregivers_request WHERE caregiver_selection = '{user_fetch[8]}' AND carer_id = '{user_fetch[0]}' AND request_status = 'APPROVED'")
            caretaker_approved_req = c.fetchall()
            c.execute(
                f"SELECT * FROM caregivers_request WHERE caregiver_selection = '{user_fetch[8]}' AND carer_id = '{user_fetch[0]}' AND request_status = 'DECLINED'")
            caretaker_declined_req = c.fetchall()
            if user_fetch:
                user_type = "caretaker"
            conn.close()
        return render_template('dashboard.html', user=user_fetch, user_type=user_type, locations=locations,
                               caretakers_details=caretakers_details, all_locations=all_locations,
                               care_requests=care_requests,
                               caretaker_approved_req=caretaker_approved_req,
                               caretaker_declined_req=caretaker_declined_req,
                               customer_req_requested=customer_req_requested,
                               customer_req_approved=customer_req_approved,
                               customer_req_declined=customer_req_declined)
    return redirect(url_for('logout'))


@app.route('/signup')
def signup_selection():
    return render_template("signup.html")


@app.route('/logout')
def logout():
    global secret_cookie
    # Create a response
    response = make_response(redirect(url_for('home')))
    # Set the cookie with an expiration time in the past (0 seconds)
    cookie_secret = request.cookies.get("_secret_cookie")
    data = check_cookie(cookie_secret)
    if data:
        response.set_cookie('_secret_cookie', '', expires=0)
        response.set_cookie('loggedIn', '', expires=0)
        # response.set_cookie('session', '', expires=0)
        conn = psycopg2.connect(**db_params)
        # Create a cursor object
        c = conn.cursor()
        c.execute(f"DELETE FROM cookie_collector WHERE secret_cookie='{cookie_secret}'")
        conn.commit()
        conn.close()
    return response


def is_duplicate_entry(cursor, customer_id, care_date, caregiver_selection, carer_id):
    # Define the SQL query with placeholders
    sql_query_requested = """
            SELECT COUNT(*)
            FROM caregivers_request
            WHERE customer_id = %s AND care_date = %s AND caregiver_selection = %s AND request_status = 'REQUESTED' AND carer_id = %s
        """

    # Execute the SQL query with parameters
    cursor.execute(sql_query_requested, (customer_id, care_date, caregiver_selection, carer_id))
    count = cursor.fetchone()[0]

    msg = "Already Care Request is Sent on Selected Date"

    if not count:
        # Define another SQL query with placeholders
        sql_query_approved = """
                SELECT COUNT(*)
                FROM caregivers_request
                WHERE care_date = %s AND caregiver_selection = %s AND request_status = 'APPROVED' AND carer_id = %s
            """

        # Execute the second SQL query with parameters
        cursor.execute(sql_query_approved, (care_date, caregiver_selection, carer_id))
        count = cursor.fetchone()[0]

        if count:
            msg = "Selected Care Taker is Not available"

    return count > 0, msg


def generate_inbetween_dates(start_date, end_date, step=1):
    date_list = []
    current_date = datetime.strptime(start_date, "%Y-%m-%d")
    end_date = datetime.strptime(end_date, "%Y-%m-%d")

    while current_date <= end_date:
        date_list.append(current_date)
        current_date += timedelta(days=step)

    return date_list


@app.route('/submit_caregiver_data', methods=['POST'])
def submit_caregiver_data():
    cookie_secret = request.cookies.get("_secret_cookie")
    check_data = check_cookie(cookie_secret)
    if check_data:
        try:
            data = request.json
            conn = psycopg2.connect(**db_params)
            cursor = conn.cursor()
            customer_id = check_data[2]
            date_list = generate_inbetween_dates(data["care_from_date"], data["care_to_date"])
            for chk_date in date_list:
                dupcount, dupmsg = is_duplicate_entry(cursor, customer_id, chk_date.strftime('%Y-%m-%d'), data['caregiver_selection'],
                                                      data['carer_id'])
                if dupcount:
                    conn.close()
                    return jsonify({'message': dupmsg}), 400
            for chk_date in date_list:
                sql_query = """
                        INSERT INTO caregivers_request (customer_id, care_date, caregiving_location,
                            caregiver_selection, caregiver_salary, contact_number, request_status, carer_id, care_role)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """
                # Execute the SQL query with parameters
                cursor.execute(sql_query, (customer_id, chk_date.strftime('%Y-%m-%d'), data['caregiving_location'],
                                       data['caregiver_selection'], data['caregiver_salary'], data['contact_number'],
                                       'REQUESTED', data['carer_id'], str(data["care_role"]).upper()))
                conn.commit()
            conn.close()
            return jsonify({'message': 'Request created Successfully'}), 200
        except Exception as e:
            return jsonify({'message': 'An error occurred'}), 500
    else:
        return redirect(url_for("logout"))


@app.route("/delete_request/<request_id>")
def delete_request(request_id):
    cookie_secret = request.cookies.get("_secret_cookie")
    data = check_cookie(cookie_secret)
    if data:
        conn = psycopg2.connect(**db_params)
        cursor = conn.cursor()
        customer_id = secret_cookie.get(request.cookies.get("_secret_cookie"))
        cursor.execute(
            f"""SELECT * FROM caregivers_request WHERE customer_id = '{customer_id}' AND request_id = '{request_id}' AND request_status = 'REQUESTED'""")
        delete_confirm = cursor.fetchone()
        if delete_confirm:
            delete_query = """
                    DELETE FROM caregivers_request WHERE request_id = %s AND customer_id = %s
                """
            # Execute the SQL query with parameters
            cursor.execute(delete_query, (request_id, customer_id))
            # Commit the transaction to make the changes permanent
            conn.commit()
        conn.close()
        return redirect(url_for("dashboard"))
    return redirect(url_for("logout"))


@app.route("/get_caregiver_data", methods=["POST"])
def get_caregiver_data():
    cookie_secret = request.cookies.get("_secret_cookie")
    chk_data = check_cookie(cookie_secret)
    if chk_data:
        try:
            data = request.json
            conn = psycopg2.connect(**db_params)
            cursor = conn.cursor()
            customer_id = chk_data[2]
            request_id = data['requestId']
            sql_query = """
                    SELECT * FROM caregivers_request WHERE customer_id = %s AND request_id = %s AND request_status = 'REQUESTED'
                """

            # Execute the SQL query with parameters
            cursor.execute(sql_query, (customer_id, request_id))

            # Fetch the first row from the result set
            get_data = cursor.fetchone()
            cursor.close()
            conn.close()
            if not get_data:
                return jsonify({'message': 'Requested Data Not Found'}), 400
            return jsonify({'message': 'Request Data Found', 'data': get_data}), 200
        except Exception as e:
            return jsonify({'message': 'An error occurred'}), 500
    else:
        return redirect(url_for("logout"))


@app.route("/edit_submit", methods=["POST"])
def edit_submission():
    cookie_secret = request.cookies.get("_secret_cookie")
    data = check_cookie(cookie_secret)
    if data:
        try:
            data = request.json
            conn = psycopg2.connect(**db_params)
            cursor = conn.cursor()
            customer_id = secret_cookie.get(request.cookies.get("_secret_cookie"))
            request_id = data['requestId']
            select_query = """
                    SELECT * FROM caregivers_request
                    WHERE customer_id = %s AND request_id = %s AND request_status = 'REQUESTED'
                """
            editservice_location = data["editserviceLocation"]
            edit_contact_number = data["editcontactNumber"]
            # Execute the select query with parameters
            cursor.execute(select_query, (customer_id, request_id))

            # Fetch the first row from the result set
            get_data = cursor.fetchone()
            if get_data:
                update_service_location_query = """
                            UPDATE caregivers_request
                            SET caregiving_location = %s
                            WHERE customer_id = %s AND request_id = %s
                        """
                update_contact_number_query = """
                            UPDATE caregivers_request
                            SET contact_number = %s
                            WHERE customer_id = %s AND request_id = %s
                        """
                # Execute the update queries with parameters
                if editservice_location:
                    cursor.execute(update_service_location_query, (editservice_location, customer_id, request_id))
                if edit_contact_number:
                    cursor.execute(update_contact_number_query, (edit_contact_number, customer_id, request_id))
                    # Commit the transaction to make the changes permanent
                conn.commit()
                conn.close()
                return jsonify({'message': 'Request Edited Successfully'}), 200
            else:
                conn.close()
                return jsonify({'message': 'Submitted Data Not Found'}), 400
        except Exception as e:
            return jsonify({'message': 'An error occurred'}), 500
    else:
        return redirect(url_for("logout"))


@app.route("/get_care_request", methods=["POST"])
def get_care_request():
    """
    This method is for caretaker
    :return: care requests to caretaker
    """
    cookie_secret = request.cookies.get("_secret_cookie")
    chk_data = check_cookie(cookie_secret)
    if chk_data:
        try:
            data = request.json
            conn = psycopg2.connect(**db_params)
            cursor = conn.cursor()
            caretaker_mail = chk_data[2]
            select_caretaker_id_query = """
                    SELECT id FROM caretaker_users WHERE email = %s
                """

            # Execute the query to get the caretaker's ID
            cursor.execute(select_caretaker_id_query, (caretaker_mail,))

            # Fetch the caretaker's ID
            caretaker_id = cursor.fetchone()
            data_request_id = data["requestId"]
            if caretaker_id:
                # Define the SQL query to get the caregiver's request
                select_care_request_query = """
                        SELECT * FROM caregivers_request WHERE carer_id = %s AND request_id = %s
                    """

                # Execute the query to get the caregiver's request
                cursor.execute(select_care_request_query, (str(caretaker_id[0]), data_request_id))

                # Fetch the caregiver's request
                care_request = cursor.fetchone()

                if care_request:
                    # Define the SQL query to get the customer's name by email
                    select_customer_name_query = """
                            SELECT username FROM customer_users WHERE email = %s
                        """

                    # Execute the query to get the customer's name
                    cursor.execute(select_customer_name_query, (care_request[1],))

                    # Fetch the customer's name
                    customer_name = cursor.fetchone()[0]

                    return jsonify({'message': 'Request fetched successfully', 'data': care_request,
                                    'customer_name': customer_name}), 200
            return jsonify({'message': 'Request Not found'}), 400
        except Exception as e:
            return jsonify({'message': 'An error occurred'}), 500
    else:
        return redirect(url_for("logout"))


@app.route("/request_actions", methods=["POST"])
def final_request_actions():
    cookie_secret = request.cookies.get("_secret_cookie")
    chk_data = check_cookie(cookie_secret)
    if chk_data:
        try:
            data = request.json
            if data["request_action"] not in ['APPROVED', 'DECLINED']:
                return jsonify({'message': 'Unable To Modify Request, Refresh and Try Again'}), 400
            conn = psycopg2.connect(**db_params)
            cursor = conn.cursor()
            caretaker_mail = chk_data[2]
            select_caretaker_id_query = """
                    SELECT id FROM caretaker_users WHERE email = %s
                """

            # Execute the query to get the caretaker's ID
            cursor.execute(select_caretaker_id_query, (caretaker_mail,))

            # Fetch the caretaker's ID
            caretaker_id = cursor.fetchone()
            data_request_id = data["requestId"]
            if caretaker_id:
                # Define the SQL query to get the caregiver's request
                select_care_request_query = """
                        SELECT request_id, care_date, request_status FROM caregivers_request
                        WHERE carer_id = %s AND request_status = 'REQUESTED' AND request_id = %s
                    """

                # Execute the query to get the caregiver's request
                cursor.execute(select_care_request_query, (str(caretaker_id[0]), data_request_id))

                # Fetch the caregiver's request
                carerequest = cursor.fetchone()
                request_action = data["request_action"]
                if carerequest:
                    # Define the SQL query to update the caregiver's request status
                    update_request_status_query = """
                            UPDATE caregivers_request
                            SET request_status = %s
                            WHERE carer_id = %s AND request_id = %s AND care_date = %s
                        """

                    # Execute the query to update the request status
                    cursor.execute(update_request_status_query,
                                   (request_action, str(caretaker_id[0]), data_request_id, carerequest[1]))

                    # Commit the transaction to make the changes permanent
                    conn.commit()

                    msg = "Care Request Declined Successfully"

                    if request_action.upper() == 'APPROVED':
                        # Define the SQL query to get request IDs for the same date and caretaker
                        select_request_ids_query = """
                                SELECT request_id FROM caregivers_request
                                WHERE care_date = %s AND carer_id = %s AND request_status = 'REQUESTED'
                            """

                        # Execute the query to get request IDs
                        cursor.execute(select_request_ids_query, (carerequest[1], str(caretaker_id[0])))

                        # Fetch the request IDs
                        req_ids = cursor.fetchall()

                        for i in req_ids:
                            # Define the SQL query to update request status to 'DECLINED'
                            update_request_status_query = """
                                    UPDATE caregivers_request
                                    SET request_status = 'DECLINED'
                                    WHERE request_id = %s
                                """

                            # Execute the query to update request status
                            cursor.execute(update_request_status_query, (i[0],))
                            conn.commit()

                        msg = "Care Request Approved Successfully"

                    return jsonify({'message': msg}), 200

            return jsonify({'message': 'Request Not found'}), 400
        except Exception as e:
            return jsonify({'message': 'An error occurred'}), 500
    else:
        return redirect(url_for("logout"))


@app.route("/request_creation_page", methods=['GET', 'POST'])
def request_creation_page():
    cookie_secret = request.cookies.get("_secret_cookie")
    chk_data = check_cookie(cookie_secret)
    if chk_data:
        try:
            conn = psycopg2.connect(**db_params)
            c = conn.cursor()
            c.execute(
                "SELECT id, locality, name, work_experience, time_availability, salary_package, gender FROM caretaker_users")
            caretakers_details = c.fetchall()
            caretakers_details = json.dumps(
                [{'name': name, 'location': locality, 'id': care_id, 'work_experience': w_exp,
                  'time_availability': ava_time, 'salary_package': sal, 'gender': gender}
                 for care_id, locality, name, w_exp, ava_time, sal, gender in caretakers_details])
            c.execute(
                "SELECT DISTINCT locality FROM caretaker_users UNION SELECT DISTINCT locality FROM customer_users")
            all_locations = c.fetchall()
            c.execute("SELECT DISTINCT locality FROM caretaker_users")
            locations = c.fetchall()
            conn.close()
            # expiration_time = datetime.now() + timedelta(seconds=100000)

            # Convert it to a Unix timestamp
            # expires = expiration_time.timestamp()
            response = make_response(render_template("create_request.html",
                                     caretakers_details=caretakers_details, all_locations=all_locations,
                                                     locations=locations))
            response.set_cookie('_secret_cookie', cookie_secret)
            response.set_cookie('loggedIn', 'true')
            return response
        except Exception:
            pass
    return redirect(url_for("logout"))


@app.route("/caretaker_profile", methods=["GET", "POST"])
def profile_page():
    cookie_secret = request.cookies.get("_secret_cookie")
    chk_data = check_cookie(cookie_secret)
    username = None
    email = None
    locality = None
    aid_number = None
    pan_number = None
    mobile_no = None
    name = None
    work = None
    time_val = None
    salary = None
    gender = None
    user_type = "caretaker"
    msg = None
    if chk_data and request.method == "POST":
        try:
            msg = "Unable to Update Account Details"
            data = request.form
            wrk_yrs = data["work_experience_yrs"]
            wrk_mnt = data["work_experience_mnt"]
            locality = str(data["locality"]).upper()
            mob_no = data["mobile_number"]
            time_val = data["time_availability"]
            salary = data["salary_package"]
            wrk = f"Years: {wrk_yrs} Month: {wrk_mnt}"
            conn = psycopg2.connect(**db_params)
            c = conn.cursor()
            upd_query = """
                        UPDATE caretaker_users SET locality = %s, mobile_number = %s, work_experience = %s, time_availability = %s,
                        salary_package = %s WHERE email = %s
                    """
            upd_val = (locality, mob_no, wrk, time_val, salary, chk_data[2])
            c.execute(upd_query, upd_val)
            conn.commit()
            msg = "Account Details Updated Successfully"
            conn.close()
        except Exception:
            pass
    if chk_data:
        try:
            conn = psycopg2.connect(**db_params)
            c = conn.cursor()
            c.execute(f"SELECT * FROM caretaker_users WHERE email='{chk_data[2]}'")
            user_fetch = c.fetchone()
            if user_fetch:
                username = user_fetch[1]
                email = user_fetch[2]
                locality = str(user_fetch[4]).capitalize()
                aid_number = user_fetch[5]
                pan_number = user_fetch[6]
                mobile_no = user_fetch[7]
                name = user_fetch[8]
                work = user_fetch[9]
                time_val = user_fetch[10]
                salary = user_fetch[11]
                gender = user_fetch[12]
            return render_template("profile_page.html", user_type=user_type,
                                   username=username, email=email, locality=locality, aid_number=aid_number,
                                   pan_number=pan_number, mobile_no=mobile_no, name=name, work=work,
                                   time_val=time_val, salary=salary, gender=gender, msg=msg)
        except Exception:
            pass
    return redirect(url_for("logout"))


@app.route("/customer_profile", methods=["GET", "POST"])
def customer_profile_page():
    cookie_secret = request.cookies.get("_secret_cookie")
    chk_data = check_cookie(cookie_secret)
    username = None
    email = None
    locality = None
    aid_number = None
    pan_number = None
    mobile_no = None
    user_type = "customer"
    msg = None
    if chk_data and request.method == "POST":
        try:
            msg = "Unable to Modify Account"
            data = request.form
            locality = str(data["locality"]).upper()
            mobile_no = data["mobile_number"]
            conn = psycopg2.connect(**db_params)
            c = conn.cursor()
            upd_query = """
                        UPDATE customer_users SET locality = %s, mobile_number = %s WHERE email = %s
                    """
            upd_val = (locality, mobile_no, chk_data[2])
            c.execute(upd_query, upd_val)
            conn.commit()
            msg = "Account Details Updated Successfully"
            conn.close()
        except Exception:
            pass
    if chk_data:
        try:
            conn = psycopg2.connect(**db_params)
            c = conn.cursor()
            c.execute(f"SELECT * FROM customer_users WHERE email='{chk_data[2]}'")
            user_fetch = c.fetchone()
            username = user_fetch[1]
            email = user_fetch[2]
            locality = str(user_fetch[4]).capitalize()
            aid_number = user_fetch[5]
            pan_number = user_fetch[6]
            mobile_no = user_fetch[7]
            return render_template("profile_page.html", user_type=user_type,
                                   username=username, email=email, locality=locality, aid_number=aid_number,
                                   pan_number=pan_number, mobile_no=mobile_no, msg=msg)
        except Exception:
            pass
    return redirect(url_for("logout"))


@app.route("/bulk_approval", methods=["POST"])
def bulk_approval():
    cookie_secret = request.cookies.get("_secret_cookie")
    chk_data = check_cookie(cookie_secret)
    if chk_data:
        data = request.json["requestIds"]
        conn = psycopg2.connect(**db_params)
        c = conn.cursor()
        dates_val = []
        for i in data:
            sql_q = "SELECT care_date FROM CAREGIVERS_REQUEST WHERE request_id = %s and request_status = %s"
            c.execute(sql_q, (i, "REQUESTED"))
            val = c.fetchone()[0]
            if val:
                if val not in dates_val:
                    dates_val.append(val)
                else:
                    conn.close()
                    return jsonify({'message': 'Cannot Select Same Dates'}), 400
            else:
                conn.close()
                return jsonify({'message': 'Unable to Approve Given Request'}), 400
        msg = "Unable to Approve Given Request"
        for req_id in data:
            caretaker_mail = chk_data[2]
            select_caretaker_id_query = """
                        SELECT id FROM caretaker_users WHERE email = %s
                    """

            # Execute the query to get the caretaker's ID
            c.execute(select_caretaker_id_query, (caretaker_mail,))

            # Fetch the caretaker's ID
            caretaker_id = c.fetchone()
            data_request_id = req_id
            if caretaker_id:
                # Define the SQL query to get the caregiver's request
                select_care_request_query = """
                            SELECT request_id, care_date, request_status FROM caregivers_request
                            WHERE carer_id = %s AND request_status = 'REQUESTED' AND request_id = %s
                        """

                # Execute the query to get the caregiver's request
                c.execute(select_care_request_query, (str(caretaker_id[0]), data_request_id))

                # Fetch the caregiver's request
                carerequest = c.fetchone()
                request_action = "APPROVED"
                if carerequest:
                    # Define the SQL query to update the caregiver's request status
                    update_request_status_query = """
                                UPDATE caregivers_request
                                SET request_status = %s
                                WHERE carer_id = %s AND request_id = %s AND care_date = %s
                            """

                    # Execute the query to update the request status
                    c.execute(update_request_status_query,
                                   (request_action, str(caretaker_id[0]), data_request_id, carerequest[1]))

                    # Commit the transaction to make the changes permanent
                    conn.commit()

                    if request_action.upper() == 'APPROVED':
                        # Define the SQL query to get request IDs for the same date and caretaker
                        select_request_ids_query = """
                                    SELECT request_id FROM caregivers_request
                                    WHERE care_date = %s AND carer_id = %s AND request_status = 'REQUESTED'
                                """

                        # Execute the query to get request IDs
                        c.execute(select_request_ids_query, (carerequest[1], str(caretaker_id[0])))

                        # Fetch the request IDs
                        req_ids = c.fetchall()

                        for i in req_ids:
                            # Define the SQL query to update request status to 'DECLINED'
                            update_request_status_query = """
                                        UPDATE caregivers_request
                                        SET request_status = 'DECLINED'
                                        WHERE request_id = %s
                                    """

                            # Execute the query to update request status
                            c.execute(update_request_status_query, (i[0],))
                            conn.commit()

                        msg = "Selected Care Requests Approved Successfully"
        if "Successfully" in msg:
            return jsonify({'message': msg}), 200

    return jsonify({'message': 'Request Not found'}), 400


@app.route("/bulk_disapproval", methods=["POST"])
def bulk_disapproval():
    cookie_secret = request.cookies.get("_secret_cookie")
    chk_data = check_cookie(cookie_secret)
    if chk_data:
        data = request.json["requestIds"]
        conn = psycopg2.connect(**db_params)
        c = conn.cursor()
        dates_val = []
        for i in data:
            sql_q = "SELECT care_date FROM CAREGIVERS_REQUEST WHERE request_id = %s and request_status = %s"
            c.execute(sql_q, (i, "REQUESTED"))
            val = c.fetchone()[0]
            if val:
                dates_val.append(val)
            else:
                conn.close()
                return jsonify({'message': 'Unable to Decline Selected Requests'}), 400
        msg = "Unable to Decline Given Requests"
        for req_id in data:
            caretaker_mail = chk_data[2]
            select_caretaker_id_query = """
                        SELECT id FROM caretaker_users WHERE email = %s
                    """

            # Execute the query to get the caretaker's ID
            c.execute(select_caretaker_id_query, (caretaker_mail,))

            # Fetch the caretaker's ID
            caretaker_id = c.fetchone()
            data_request_id = req_id
            if caretaker_id:
                # Define the SQL query to get the caregiver's request
                select_care_request_query = """
                            SELECT request_id, care_date, request_status FROM caregivers_request
                            WHERE carer_id = %s AND request_status = 'REQUESTED' AND request_id = %s
                        """

                # Execute the query to get the caregiver's request
                c.execute(select_care_request_query, (str(caretaker_id[0]), data_request_id))

                # Fetch the caregiver's request
                carerequest = c.fetchone()
                request_action = "DECLINED"
                if carerequest:
                    # Define the SQL query to update the caregiver's request status
                    update_request_status_query = """
                                UPDATE caregivers_request
                                SET request_status = %s
                                WHERE carer_id = %s AND request_id = %s AND care_date = %s
                            """

                    # Execute the query to update the request status
                    c.execute(update_request_status_query,
                                   (request_action, str(caretaker_id[0]), data_request_id, carerequest[1]))

                    # Commit the transaction to make the changes permanent
                    conn.commit()
                    msg = "Selected Care Requests Declined Successfully"
        if "Successfully" in msg:
            return jsonify({'message': msg}), 200

    return jsonify({'message': 'Request Not found'}), 400


@app.route("/forgot_password", methods=["GET", "POST"])
def forgot_password():
    msg = None
    if request.method == "POST":
        try:
            data = request.form
            email = data["email"]
            domain = data["domain"]
            conn = psycopg2.connect(**db_params)
            c = conn.cursor()
            customer_sql = f"SELECT * FROM customer_users WHERE email = '{email}'"
            caretaker_sql = f"SELECT * FROM caretaker_users WHERE email = '{email}'"
            c.execute(customer_sql)
            usr_chk = c.fetchone()
            if not usr_chk:
                c.execute(caretaker_sql)
                usr_chk = c.fetchone()
            if not usr_chk:
                conn.close()
                msg = "Mail ID not Found"
                return render_template("forgot_password.html", msg=msg)
            if usr_chk:
                ins_query = """INSERT INTO reset_password (email_id, pass_keys)
                    VALUES (%s, %s)"""
                a = ""
                for i in range(10):
                    a += random.SystemRandom().choice(string.ascii_uppercase + string.digits)
                secret_code = "".join(random.sample([*a], len([*a])))
                ins_val = (email, secret_code)
                c.execute(ins_query, ins_val)
                conn.commit()
                conn.close()
                subject = "RESET PASSWORD LINK"
                msg_content = Message(subject, sender='careapptest001@gmail.com', recipients=[email])
                msg_body = "Click on the below link to reset your password...\n"
                msg_body += f"{domain.replace('/forgot_password','/reset_password/')}{secret_code}"
                msg_content.body = msg_body
                mail.send(msg_content)
                msg = "Reset Password Link Sent Successfully"
        except Exception as e:
            msg = "Unable to process request"

    return render_template("forgot_password.html", msg=msg)


@app.route("/reset_password/<code>", methods=["GET", "POST"])
def reset_password(code):
    msg = None
    if request.method == "POST" and code:
        try:
            data = request.form
            password = data["new_password"]
            confirm_password = data["confirm_password"]
            if password == confirm_password:
                conn = psycopg2.connect(**db_params)
                c = conn.cursor()
                code_sql = f"SELECT * FROM reset_password WHERE pass_keys = '{code}'"
                c.execute(code_sql)
                chk_data = c.fetchone()
                cus_query = f"SELECT * FROM customer_users WHERE email = '{chk_data[1]}'"
                care_query = f"SELECT * FROM caretaker_users WHERE email = '{chk_data[1]}'"
                c.execute(cus_query)
                usr_fetch = c.fetchone()
                tbl_type = "customer_users"
                if not usr_fetch:
                    c.execute(care_query)
                    usr_fetch = c.fetchone()
                    tbl_type = "caretaker_users"
                if not usr_fetch:
                    raise Exception("Mail ID Not found")
                if usr_fetch:
                    upd_query = f"UPDATE {tbl_type} SET password = '{password}' WHERE email = '{chk_data[1]}'"
                    c.execute(upd_query)
                    conn.commit()
                    del_query = f"""DELETE FROM reset_password WHERE pass_keys = '{code}'"""
                    c.execute(del_query)
                    conn.commit()
                    conn.close()
                    subject = "PASSWORD RESET SUCCESSFULLY"
                    msg_content = Message(subject, sender='careapptest001@gmail.com', recipients=[chk_data[1]])
                    msg_body = ("PASSWORD RESET SUCCESSFULL...\nKindly login with your new password...\n\nTHANKS,"
                                "\nCAREAPP")
                    msg_content.body = msg_body
                    mail.send(msg_content)
                    msg = "Reset Password Successfully"
                    return "<h1 style='color:green;'>"+msg+"</h1><script>setTimeout(function(){window.open('/','_self');},1500);</script>"
                else:
                    raise Exception("Password not matched")
        except Exception as e:
            msg = "Unable to process request... Try again"
            return "<h1 style='color:red;'>"+msg+"</h1><script>setTimeout(function(){window.open('/','_self');},1500);</script>"

    if code and request.method == "GET":
        conn = psycopg2.connect(**db_params)
        c = conn.cursor()
        code_sql = f"SELECT * FROM reset_password WHERE pass_keys = '{code}'"
        c.execute(code_sql)
        chk_data = c.fetchone()
        conn.close()
        if chk_data:
            return render_template("reset_password.html", code=code)

    return "<h1 style='color:red;'>RESET URL NOT FOUND<script>setTimeout(function(){window.open('/','_self');},1500);</script></h1>"


@app.route("/admin", methods=["GET", "POST"])
def admin():
    global admin_secret

    secret = request.cookies.get("_admin_cookie")
    if request.method == "POST" and admin_secret.get(secret) is None:
        form_data = request.form
        if form_data["username"] == "admin" and form_data["password"] == "admin":
            response = make_response(redirect(url_for('admin_dashboard')))  # Redirect to the dashboard URL
            expiration_time = datetime.now() + timedelta(seconds=100000)

            # Convert it to a Unix timestamp
            expires = expiration_time.timestamp()
            response.set_cookie('adminloggedIn', 'true')
            a = ""
            for i in range(10):
                a += random.SystemRandom().choice(string.ascii_uppercase + string.digits)
            secret_code = "".join(random.sample([*a], len([*a])))
            admin_secret[secret_code] = "admin"
            response.set_cookie('_admin_cookie', secret_code)
            return response
    if admin_secret.get(secret):
        return redirect(url_for("admin_dashboard"))
    return render_template("admin_login.html")


@app.route("/admin_dashboard")
def admin_dashboard():
    admin_secret = request.cookies.get("_admin_cookie")
    if admin_secret:
        conn = psycopg2.connect(**db_params)
        c = conn.cursor()
        code_sql = "SELECT * FROM caregivers_request"
        c.execute(code_sql)
        requests = c.fetchall()
        code_sql = "SELECT id,email FROM caretaker_users"
        c.execute(code_sql)
        caretaker_users = c.fetchall()
        caretaker_dict = {}  # Create an empty dictionary to store the results

        for row in caretaker_users:
            user_id, user_mail = str(row[0]), row[1]  # Unpack the values from the row
            caretaker_dict[user_id] = user_mail

        all_requests = []
        for i in range(0, len(requests)):
            all_requests.append(list(requests[i]))
            all_requests[i][8] = caretaker_dict[requests[i][8]]

        return render_template("admin_dashboard.html", all_requests=all_requests,
                               all_count=len(all_requests))
    else:
        return redirect(url_for("admin_logout"))


@app.route("/admin_logout")
def admin_logout():
    global admin_secret
    secret = request.cookies.get("_admin_cookie")
    if secret:
        response = make_response(redirect(url_for('admin')))
        response.set_cookie('_admin_cookie', '', expires=0)
        response.set_cookie('adminloggedIn', '', expires=0)
        del admin_secret[secret]
        return response
    else:
        return redirect(url_for("admin"))


if __name__ == '__main__':
    create_table()  # Create the table when the app starts
    # app.run(port=8002, debug=True)
    app.run(host="0.0.0.0", port=8002, debug=True)
