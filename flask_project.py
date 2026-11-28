from flask import Flask, render_template

app1 = Flask(__name__)

@app1.route("/")
def home():
    return "This is my first flask route"

@app1.route("/hello/<name>")
def greet(name):
    return f"<h1>Hello {name}!</h1>"

if __name__ == "__main__":
    app1.run(debug=True)