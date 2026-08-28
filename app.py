from collections import defaultdict
from flask import Flask, jsonify, request, render_template
import graph_client as graph

app = Flask(__name__)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/messages")
def api_messages():
    folder = request.args.get("folder", "inbox")
    search = request.args.get("search") or None
    unread_only = request.args.get("unread_only") == "true"
    try:
        messages = graph.list_messages(folder=folder, search=search, unread_only=unread_only)
        return jsonify(messages)
    except RuntimeError as e:
        return jsonify({"error": str(e)}), 401


@app.route("/api/digest")
def api_digest():
    try:
        messages = graph.list_messages(folder="inbox", unread_only=True, top=100)
    except RuntimeError as e:
        return jsonify({"error": str(e)}), 401
    groups = defaultdict(list)
    for m in messages:
        sender = (m.get("from") or {}).get("emailAddress", {}).get("address", "unknown")
        groups[sender].append({"id": m["id"], "subject": m.get("subject"), "receivedDateTime": m.get("receivedDateTime")})
    return jsonify([{"sender": s, "count": len(v), "messages": v} for s, v in
                    sorted(groups.items(), key=lambda kv: -len(kv[1]))])


@app.route("/api/events")
def api_events():
    days = request.args.get("days", 7, type=int)
    try:
        events = graph.list_events(days_ahead=days)
        return jsonify(events)
    except RuntimeError as e:
        return jsonify({"error": str(e)}), 401


@app.route("/api/messages/<message_id>/read", methods=["POST"])
def api_mark_read(message_id):
    is_read = request.json.get("isRead", True)
    graph.mark_read(message_id, is_read)
    return jsonify({"ok": True})


@app.route("/api/messages/<message_id>/flag", methods=["POST"])
def api_flag(message_id):
    flagged = request.json.get("flagged", True)
    graph.flag_message(message_id, flagged)
    return jsonify({"ok": True})


@app.route("/api/messages/<message_id>/archive", methods=["POST"])
def api_archive(message_id):
    graph.move_message(message_id, "archive")
    return jsonify({"ok": True})


@app.route("/api/messages/<message_id>", methods=["DELETE"])
def api_delete(message_id):
    graph.delete_message(message_id)
    return jsonify({"ok": True})


@app.route("/api/messages/<message_id>/reply", methods=["POST"])
def api_reply(message_id):
    comment = request.json.get("comment", "")
    graph.reply_message(message_id, comment)
    return jsonify({"ok": True})


@app.route("/api/send", methods=["POST"])
def api_send():
    data = request.json
    graph.send_mail(data["to"], data["subject"], data["body"])
    return jsonify({"ok": True})


if __name__ == "__main__":
    app.run(debug=True, port=5000)
