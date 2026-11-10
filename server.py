"""
RestoVision AI - Backend Server avec Authentification Restaurant & Payload JWT
Port: 8085
"""
import os, sys, json, http.server, socketserver, urllib.parse, urllib.request

PORT = 8085
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)

from auth_engine import AuthEngine, handle_auth_routes, get_authenticated_user

auth_engine = AuthEngine(os.path.join(BASE_DIR, "accounts.db"))

TABLES = [
    {"id": 1, "name": "Table 01 (Fenetre)", "status": "Libre", "seats": 4, "time_in_state_min": 12},
    {"id": 2, "name": "Table 02 (Centrale)", "status": "Occupee", "seats": 2, "time_in_state_min": 35},
    {"id": 3, "name": "Table 03 (Terrasse)", "status": "A debarrasser", "seats": 6, "time_in_state_min": 8},
    {"id": 4, "name": "Table 04 (Bar)", "status": "Occupee", "seats": 2, "time_in_state_min": 50},
    {"id": 5, "name": "Table 05 (Terrasse)", "status": "Libre", "seats": 4, "time_in_state_min": 25},
    {"id": 6, "name": "Table 06 (Alcove)", "status": "A debarrasser", "seats": 4, "time_in_state_min": 14},
    {"id": 7, "name": "Table 07 (Banquette)", "status": "Occupee", "seats": 4, "time_in_state_min": 18},
    {"id": 8, "name": "Table 08 (Haute)", "status": "Libre", "seats": 2, "time_in_state_min": 40}
]

HOURLY_STAFF_FORECAST = [
    {"hour": "11h", "expected_covers": 15, "recommended_servers": 2},
    {"hour": "12h", "expected_covers": 58, "recommended_servers": 4},
    {"hour": "13h", "expected_covers": 72, "recommended_servers": 5},
    {"hour": "14h", "expected_covers": 30, "recommended_servers": 2},
    {"hour": "15h", "expected_covers": 10, "recommended_servers": 1},
    {"hour": "18h", "expected_covers": 22, "recommended_servers": 2},
    {"hour": "19h", "expected_covers": 65, "recommended_servers": 4},
    {"hour": "20h", "expected_covers": 85, "recommended_servers": 5},
    {"hour": "21h", "expected_covers": 70, "recommended_servers": 4},
    {"hour": "22h", "expected_covers": 25, "recommended_servers": 2}
]

def handle_get(handler, parsed):
    if parsed.path == "/api/tables":
        handler.send_response(200)
        handler.send_header("Content-Type", "application/json")
        handler.end_headers()
        handler.wfile.write(json.dumps({"tables": TABLES}).encode("utf-8"))
        return True
    
    if parsed.path == "/api/staff_stats":
        handler.send_response(200)
        handler.send_header("Content-Type", "application/json")
        handler.end_headers()
        to_clear = [t for t in TABLES if t["status"] == "A debarrasser"]
        handler.wfile.write(json.dumps({
            "forecast": HOURLY_STAFF_FORECAST,
            "total_tables": len(TABLES),
            "free_tables": len([t for t in TABLES if t["status"] == "Libre"]),
            "occupied_tables": len([t for t in TABLES if t["status"] == "Occupee"]),
            "tables_to_clear_count": len(to_clear),
            "tables_to_clear": to_clear
        }).encode("utf-8"))
        return True

    if parsed.path == "/api/auth/me":
        ok, user_payload = get_authenticated_user(handler, auth_engine)
        if not ok:
            handler.send_response(401)
            handler.send_header("Content-Type", "application/json")
            handler.end_headers()
            handler.wfile.write(json.dumps({"success": False, "error": user_payload}).encode("utf-8"))
            return True
        handler.send_response(200)
        handler.send_header("Content-Type", "application/json")
        handler.end_headers()
        handler.wfile.write(json.dumps({"success": True, "user": user_payload}).encode("utf-8"))
        return True

    return False

def handle_post(handler, parsed, payload):
    # 1. Routes Auth
    if handle_auth_routes(handler, parsed, payload, auth_engine):
        return True

    # 2. Debarrasser une table
    if parsed.path == "/api/clear_table":
        tid = int(payload.get("table_id", 0))
        for t in TABLES:
            if t["id"] == tid:
                t["status"] = "Libre"
                t["time_in_state_min"] = 0
                handler.send_response(200)
                handler.send_header("Content-Type", "application/json")
                handler.end_headers()
                handler.wfile.write(json.dumps({"status": "success", "table": t}).encode("utf-8"))
                return True
        handler.send_response(404)
        handler.end_headers()
        return True
    return False

class CustomHandler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(200)
        self.end_headers()

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/health":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"status": "healthy", "service": "RestoVision_AI", "port": PORT, "auth": "enabled"}).encode("utf-8"))
            return
        if handle_get(self, parsed):
            return
        return super().do_GET()

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        content_len = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_len).decode("utf-8") if content_len > 0 else "{}"
        try:
            payload = json.loads(body)
        except Exception:
            payload = {}
        if handle_post(self, parsed, payload):
            return
        self.send_response(404)
        self.end_headers()

if __name__ == "__main__":
    socketserver.TCPServer.allow_reuse_address = True
    os.chdir(BASE_DIR)
    with socketserver.TCPServer(("", PORT), CustomHandler) as httpd:
        print(f"[RestoVision AI] Serveur actif avec Auth sur http://localhost:{PORT}")
        httpd.serve_forever()
