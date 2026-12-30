import json
import logging
import os
import sys
from flask import Flask, jsonify, request
import hvac
import pika

app = Flask(__name__)

# 1. JSON Structured Logging ke stdout
logger = logging.getLogger("helpdesk_app")
logger.setLevel(logging.INFO)
handler = logging.StreamHandler(sys.stdout)
logger.addHandler(handler)


def catat_log(level, pesan, detail=None):
  data_log = {"level": level, "service": "helpdesk-api-kel3", "message": pesan}
  if detail:
    data_log.update(detail)
  logger.info(json.dumps(data_log))


# 2. Integrasi HashiCorp Vault (Read-Only)
def ambil_rahasia_vault():
  vault_url = os.getenv("VAULT_ADDR", "http://vault:8200")
  vault_token = os.getenv("VAULT_TOKEN", "root-token-kel3")
  try:
    client = hvac.Client(url=vault_url, token=vault_token)
    baca_brankas = client.secrets.kv.v2.read_secret_version(
        path="helpdesk-secrets"
    )
    return baca_brankas["data"]["data"]
  except Exception as e:
    catat_log(
        "WARNING", "Gagal mengambil rahasia dari Vault", {"error": str(e)}
    )
    return {"db_password": "password_cadangan", "bot_api_key": "kunci_cadangan"}


# 3. Endpoint Utama Kelompok 3: POST /lapor
@app.route("/lapor", methods=["POST"])
def buat_laporan():
  data = request.get_json() or {}
  pelapor = data.get("pelapor", "Mahasiswa Anonim")
  kendala = data.get("masalah", "Tidak ada detail kendala")
  lokasi = data.get("lokasi", "Area Kampus")

  rahasia = ambil_rahasia_vault()

  tiket_laporan = {
      "pelapor": pelapor,
      "masalah": kendala,
      "lokasi": lokasi,
      "info_keamanan": (
          f"Menggunakan Bot Key: {rahasia.get('bot_api_key', '')[:4]}****"
      ),
  }

  try:
    rabbitmq_host = os.getenv("RABBITMQ_HOST", "rabbitmq")
    connection = pika.BlockingConnection(
        pika.ConnectionParameters(host=rabbitmq_host)
    )
    channel = connection.channel()
    channel.queue_declare(queue="antrean_helpdesk", durable=True)
    channel.basic_publish(
        exchange="",
        routing_key="antrean_helpdesk",
        body=json.dumps(tiket_laporan),
    )
    connection.close()

    catat_log(
        "INFO",
        "Laporan IT berhasil masuk ke antrean",
        {"pelapor": pelapor, "lokasi": lokasi},
    )
    return (
        jsonify({
            "status": "diterima",
            "pesan": "Laporan kendala IT berhasil dicatat!",
        }),
        202,
    )

  except Exception as e:
    catat_log("ERROR", "Gagal terhubung ke RabbitMQ", {"error": str(e)})
    return (
        jsonify({"status": "gagal", "pesan": "Sistem antrean sedang gangguan"}),
        500,
    )


@app.route("/health", methods=["GET"])
def health_check():
  return jsonify({"status": "sehat"}), 200


if __name__ == "__main__":
  app.run(host="0.0.0.0", port=5000)