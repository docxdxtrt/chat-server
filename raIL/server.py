import socket
import threading
import time
import sys
import os  # 👈 ДОБАВЛЕНО ТОЛЬКО ЭТО

HOST = '0.0.0.0'
PORT = int(os.environ.get("PORT", 5000))  # 👈 ИЗМЕНЕНО

users = {
    "doc": "2570",
    "oxxxy": "1703"
}

allowed_ips = ["127.0.0.1", "192.168.0."]

clients = []
active_users = {}
server_running = True


def check_ip(ip):
    return any(ip.startswith(a) for a in allowed_ips)


def broadcast(message: str, exclude_conn=None):
    for c in clients[:]:
        if exclude_conn and c == exclude_conn:
            continue
        try:
            c.send(message.encode('utf-8'))
        except:
            if c in clients:
                clients.remove(c)


def shutdown_server():
    global server_running
    server_running = False

    broadcast("CLEAR_CHAT")
    time.sleep(0.3)
    broadcast("[СЕРВЕР] Сервер выключается...")
    time.sleep(0.7)

    for c in clients[:]:
        try:
            c.send("SERVER_SHUTDOWN".encode('utf-8'))
            time.sleep(0.1)
            c.close()
        except:
            pass

    clients.clear()
    active_users.clear()
    print("Сервер остановлен.")


def handle_client(conn, addr):
    ip = addr[0]
    if not check_ip(ip):
        conn.close()
        return

    username = None
    successfully_logged_in = False

    try:
        conn.send("LOGIN".encode('utf-8'))

        username = conn.recv(1024).decode('utf-8').strip()
        password = conn.recv(1024).decode('utf-8').strip()

        if username not in users or users[username] != password:
            conn.send("DENY".encode('utf-8'))
            conn.close()
            return

        if username in active_users:
            broadcast(f"[СЕРВЕР] ПОПЫТКА ВХОДА ПОД АККАУНТОМ {username}")
            conn.send("ALREADY_IN_USE".encode('utf-8'))
            conn.close()
            return

        active_users[username] = conn
        clients.append(conn)
        successfully_logged_in = True

        conn.send("OK".encode('utf-8'))
        broadcast(f"[СЕРВЕР] {username} присоединился к чату.")

        while True:
            msg = conn.recv(1024)
            if not msg:
                break

            text = msg.decode('utf-8').strip().lower()

            if text == "clear":
                broadcast("[СЕРВЕР] Чат был очищен.")
                continue

            if text == "икс":
                print(f"Команда выключения от {username}")
                shutdown_server()
                return

            if text:
                formatted_msg = f"[{username}] {text}"
                broadcast(formatted_msg, exclude_conn=conn)

    except Exception as e:
        print(f"Ошибка в handle_client ({username}): {e}")

    finally:
        if username and username in active_users:
            active_users.pop(username, None)

        if conn in clients:
            clients.remove(conn)

        if successfully_logged_in and username and server_running:
            broadcast(f"[СЕРВЕР] {username} покинул чат.")

        try:
            conn.close()
        except:
            pass


def start():
    global server_running

    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((HOST, PORT))
    server.listen(5)

    server.settimeout(1.0)  # 👈 ВАЖНО ДЛЯ RAILWAY

    print(f"Сервер запущен на порту {PORT}")
    print("Ожидание подключений...")

    while server_running:
        try:
            conn, addr = server.accept()
            print(f"Новое подключение от {addr}")
            threading.Thread(
                target=handle_client,
                args=(conn, addr),
                daemon=True
            ).start()

        except socket.timeout:
            continue

        except:
            if not server_running:
                break

    server.close()
    print("Сервер полностью остановлен.")


if __name__ == "__main__":
    try:
        start()
    except Exception as e:
        print(f"КРИТИЧЕСКАЯ ОШИБКА: {e}")