from flask import Flask, make_response # type: ignore

app = Flask(__name__)

@app.route('/')
def hello():
    return "Hello, World!"

@app.route('/health')
def health():
    return make_response({
        "status_code"   : 200,
        "message"       : "Video Transcoding API is up and running",
        "data"          : {}
    }, 200)

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=1001)