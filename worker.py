import json
import os
import time
import pika


# Fungsi ini akan jalan otomatis setiap ada laporan masuk dari antrean RabbitMQ
def proses_tiket(ch, method, properties, body):
  # 1. Buka data laporan yang dikirim dari app.py
  tiket = json.loads(body)
  masalah = tiket.get("masalah", "").lower()

  # 2. Tugas Kelompok 3: Simulasi klasifikasi prioritas tiket
  if (
      "mati total" in masalah
      or "server" in masalah
      or "rusak" in masalah
      or "kebakaran" in masalah
  ):
    prioritas = "TINGGI (DARURAT)"
  else:
    prioritas = "NORMAL"

  print(
      f"[WORKER] Memproses laporan dari {tiket['pelapor']} di"
      f" {tiket['lokasi']}..."
  )
  time.sleep(2)  # Simulasi waktu pemrosesan selama 2 detik

  # 3. Tugas Kelompok 3: Simulasi kirim notifikasi ke teknisi (Telegram/WhatsApp)
  print(
      f"[NOTIFIKASI TELEGRAM/WA] Halo Teknisi! Ada tiket baru [{prioritas}]:"
      f" '{tiket['masalah']}' di {tiket['lokasi']}."
  )

  # 4. Beri tahu RabbitMQ bahwa laporan ini sudah selesai dikerjakan
  ch.basic_ack(delivery_tag=method.delivery_tag)


def mulai_kerja():
  rabbitmq_host = os.getenv("RABBITMQ_HOST", "rabbitmq")

  # Coba terus terhubung ke RabbitMQ sampai container RabbitMQ siap
  while True:
    try:
      connection = pika.BlockingConnection(
          pika.ConnectionParameters(host=rabbitmq_host)
      )
      break
    except Exception:
      print("[WORKER] Menunggu RabbitMQ siap...")
      time.sleep(3)

  channel = connection.channel()
  # Pastikan nama antrean sama persis dengan yang ada di app.py ('antrean_helpdesk')
  channel.queue_declare(queue="antrean_helpdesk", durable=True)

  # Ambil 1 tugas dulu, selesaikan, baru ambil tugas berikutnya
  channel.basic_qos(prefetch_count=1)
  channel.basic_consume(
      queue="antrean_helpdesk", on_message_callback=proses_tiket
  )

  print("[WORKER] Siap menerima laporan helpdesk IT...")
  channel.start_consuming()


if __name__ == "__main__":
  mulai_kerja()