from base import app
from base.com.dao.login_dao import LoginDAO
from base.com.vo.login_vo import LoginVO

from flask import Flask, request, jsonify, session, redirect, url_for, flash, render_template, make_response
from flask_jwt_extended import create_access_token, create_refresh_token, jwt_required, get_jwt_identity, verify_jwt_in_request, JWTManager
import datetime
import bcrypt
from datetime import timedelta
from functools import wraps
from werkzeug.security import check_password_hash

app.config['JWT_SECRET_KEY'] = 'your_secret_key'  # Change this to a strong key
app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(minutes=30)  # Access token expires in 30 mins
app.config['JWT_REFRESH_TOKEN_EXPIRES'] = timedelta(days=7)  # Refresh token expires in 7 days

jwt = JWTManager(app)

def login_required(role):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            try:
                verify_jwt_in_request()  # Ensure a valid token is provided
                current_user = get_jwt_identity()

                # Allow only admin users
                if role == 'admin' and current_user != 'admin':
                    return jsonify({"message": "Unauthorized access!"}), 403

                return fn(*args, **kwargs)  # Proceed to the requested route

            except Exception as e:
                return jsonify({"message": "Invalid token!", "error": str(e)}), 401

        return wrapper
    return decorator

# Function to generate access and refresh tokens
def generate_tokens(username):
    access_token = create_access_token(identity=username)
    refresh_token = create_refresh_token(identity=username)
    return access_token, refresh_token

@app.route('/admin/')
def admin_load_area():
    return render_template('admin/index.html')


@app.route('/')
def index():
    return render_template('admin/indexUser.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    return render_template('admin/login.html')


@app.route('/insert_login', methods=['POST'])
def insert_login():
    login_username = request.form.get('login_username')
    login_password = request.form.get('login_password').encode("utf-8")

    login_vo = LoginVO()
    login_dao = LoginDAO()
    login_vo.login_username = login_username

    login_vo_list = login_dao.login_validate(login_vo)
    login_list = [i.as_dict() for i in login_vo_list]

    if not login_list:
        flash("Invalid username or password!", "danger")  # Flash message for incorrect username
        return redirect(url_for('login'))

    login_username = login_list[0]['login_username']
    login_role = login_list[0]['login_role']
    hashed_login_password = login_list[0]['login_password'].encode("utf-8")

    if bcrypt.checkpw(login_password, hashed_login_password):
        if login_role == 'admin':
            access_token = create_access_token(identity={"username": login_username, "role": login_role}, expires_delta=timedelta(seconds=30))
            refresh_token = create_refresh_token(identity={"username": login_username}, expires_delta=timedelta(hours=1))

            response = make_response(redirect(url_for('admin_load_area')))
            response.set_cookie('accesstoken', value=access_token, max_age=30)
            response.set_cookie('refreshtoken', value=refresh_token, max_age=3600)
            return response
        else:
            flash("Unauthorized access!", "danger")  # Flash message for unauthorized users
            return redirect(url_for('login'))
    else:
        flash("Invalid username or password!", "danger")  # Flash message for wrong password
        return redirect(url_for('login'))



@app.route('/refresh', methods=['POST'])
@jwt_required(refresh=True)  # Requires a valid refresh token
def refresh():
    current_user = get_jwt_identity()
    new_access_token, _ = generate_tokens(current_user)  # Generate new access token
    return jsonify({"access_token": new_access_token, "message": "Token refreshed successfully!"})

# Admin-only route to load the category page



# @app.route('/insert_login', methods=['POST'])
# def insert_login():
#     username = request.form.get('login_username')
#     password = request.form.get('login_password')
#
#     login_vo = LoginVO()
#     login_dao = LoginDAO()
#     login_vo.login_username = username
#     user = login_dao.login_validate(login_vo)
#
#
#     if user:
#         if user.login_password == password:
#             session['login_id'] = user.login_id
#             return redirect(url_for('admin_load_area'))
#         else:
#             flash('Incorrect password. Please try again.', 'danger')
#     else:
#         flash('Invalid username and password. Please try again.', 'danger')
#
#     return redirect(url_for('login'))


# from flask import render_template, redirect, request, url_for, flash, session
#
# from base import app
# from base.com.dao.login_dao import LoginDAO
# from base.com.vo.login_vo import LoginVO
#
#
# @app.route('/admin/')
# def admin_load_area():
#     return render_template('admin/index.html')
#
#
# @app.route('/')
# def index():
#     return render_template('admin/indexUser.html')
#
#
# @app.route('/login', methods=['GET', 'POST'])
# def login():
#     return render_template('admin/login.html')
#
#
# @app.route('/insert_login', methods=['POST'])
# def insert_login():
#     username = request.form.get('login_username')
#     password = request.form.get('login_password')
#
#     login_vo = LoginVO()
#     login_vo.login_username = username
#     login_vo.login_password = password
#
#     login_dao = LoginDAO()
#     user = login_dao.login_validate(login_vo)
#
#     if user:
#         if user.login_password == password:
#             session['login_id'] = user.login_id
#             return redirect(url_for('admin_load_area'))
#         else:
#             flash('Incorrect password. Please try again.', 'danger')
#     else:
#         flash('Invalid username and password. Please try again.', 'danger')
#
#     return redirect(url_for('login'))
#
#
#
# # def login_required(role):
# #     def inner(fn):
# #         @wraps(fn)
# #         def decorator():
# #             try:
# #                 accesstoken = request.cookies.get('accesstoken')
# #
# #                 if accesstoken is None:
# #                     return refresh_token(fn)
# #                 else:
# #                     data = jwt.decode(accesstoken, app.config['SECRET_KEY'],
# #                                       'HS256')
# #                     login_vo = LoginVO()
# #                     login_dao = LoginDAO()
# #
# #                     login_vo.login_username = data['public_id']
# #
# #                     login_vo_list = login_dao.check_login_username(login_vo)
# #                     if login_vo_list is not None:
# #                         login_list = [i.as_dict() for i in login_vo_list]
# #
# #                         if login_list[0]['login_status'] == 1 and data[
# #                             'role'] == role:
# #                             return fn()
# #                         else:
# #                             return redirect('/')
# #                     else:
# #                         error_message = 'Unauthorized Access'
# #                         flash(error_message)
# #                         return redirect('/')
# #             except Exception as ex:
# #                 print(ex)
# #                 return refresh_token(fn)
# #
# #         return decorator
# #
# #     return inner
