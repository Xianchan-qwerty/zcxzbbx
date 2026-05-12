from flask.sessions import SecureCookieSessionInterface
from flask import Flask

app = Flask(__name__)
app.secret_key = "zenkiw0rld_s3cr3t"

serializer = app.session_interface.get_signing_serializer(app)

cookie = serializer.dumps({
    "username": "hacker",
    "role": "admin"
})

print(cookie)
