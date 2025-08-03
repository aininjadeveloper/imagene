#!/usr/bin/env python3
"""
Simple test to check if the Flask routes are working
"""
from flask import Flask

app = Flask(__name__)

@app.route('/')
def hello():
    return "<h1>Simple Test - Routes Work!</h1>"

@app.route('/test')
def test():
    return "<h1>Test route working</h1>"

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)