from flask.sessions import SecureCookieSessionInterface
from flask import Flask

app = Flask(__name__)
app.secret_key = ""

serializer = app.session_interface.get_signing_serializer(app)

cookie = serializer.dumps({
    "username": "",
    "role": ""
})

print(cookie)
