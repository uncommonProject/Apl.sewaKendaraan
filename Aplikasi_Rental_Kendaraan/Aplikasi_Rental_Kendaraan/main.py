"""Versi konsol Sistem Rental Kendaraan (integrasi semua class)."""

from datetime import date

from controllers.rental_controller import RentalController, KESALAHAN


def baca_angka(pesan):
    try:
        return int(input(pesan))
    except ValueError:
        raise ValueError("Input harus berupa angka.")


def tampil_kendaraan(daftar):
    for nomor, k in enumerate(daftar, 1):
        print(f"{nomor}. {k.info()}")


def pilih_kendaraan(daftar):
    nomor = baca_angka("Nomor kendaraan: ")
    if not 1 <= nomor <= len(daftar):
        raise ValueError("Nomor kendaraan tidak ada.")
    return daftar[nomor - 1]


def sewa(ctrl):
    id_p = input("ID pelanggan: ")
    daftar = ctrl.daftar_kendaraan()
    tampil_kendaraan(daftar)
    kendaraan = pilih_kendaraan(daftar)
    hari = baca_angka("Lama sewa (hari): ")
    tagihan = kendaraan.hitung_biaya(hari)
    metode = input("Metode bayar (Tunai/Transfer, default Tunai): ").strip()
    metode = metode or "Tunai"
    bayar = input(f"Jumlah bayar (Rp, default {tagihan:,.0f}): ").strip()
    try:
        jumlah = int(bayar) if bayar else None
    except ValueError:
        raise ValueError("Jumlah bayar harus berupa angka.")
    print(ctrl.proses_sewa(id_p, kendaraan, hari, metode_bayar=metode,
                           jumlah_bayar=jumlah))


def kembalikan(ctrl):
    daftar = ctrl.kendaraan_disewa()
    if not daftar:
        print("Tidak ada kendaraan yang sedang disewa.")
        return
    tampil_kendaraan(daftar)
    kendaraan = pilih_kendaraan(daftar)
    tanggal = input(
        f"Tanggal kembali (YYYY-MM-DD, default {date.today()}): ").strip()
    struk = ctrl.kembalikan(kendaraan, tanggal_kembali=tanggal or None)
    print(struk)


def daftar_pelanggan(ctrl):
    id_p = input("ID pelanggan: ")
    nama = input("Nama pelanggan: ")
    nik = input("NIK (16 digit): ")
    no_hp = input("No. HP (0... atau +62...): ")
    alamat = input("Alamat: ")
    sim = input("Jenis SIM (A/C, kosongkan jika belum ada): ").strip().upper()
    p = ctrl.daftarkan_pelanggan(
        id_p, nama, nik=nik, no_hp=no_hp, alamat=alamat, sim=sim or None)
    print(f"Pelanggan {p.nama} berhasil didaftarkan.")


def laporan(ctrl):
    data = ctrl.ringkasan_laporan()
    print(f"Jumlah transaksi : {data['jumlah']}")
    print(f"Total pendapatan : Rp{data['total']:,.0f}")
    for jenis, total in data["rekap"].items():
        print(f"  {jenis}: Rp{total:,.0f}")


def main():
    ctrl = RentalController()
    menu = ("\n=== RENTAL KENDARAAN ===\n"
            "1. Lihat kendaraan\n2. Daftar pelanggan\n3. Sewa kendaraan\n"
            "4. Kembalikan kendaraan\n5. Laporan\n0. Keluar")
    while True:
        print(menu)
        try:
            pilihan = input("Pilih menu: ").strip()
            if pilihan == "1":
                tampil_kendaraan(ctrl.daftar_kendaraan())
            elif pilihan == "2":
                daftar_pelanggan(ctrl)
            elif pilihan == "3":
                sewa(ctrl)
            elif pilihan == "4":
                kembalikan(ctrl)
            elif pilihan == "5":
                laporan(ctrl)
            elif pilihan == "0":
                print("Terima kasih.")
                break
            else:
                print("Menu tidak dikenal.")
        except KESALAHAN as e:
            print(f"[GAGAL] {e}")
        except KeyboardInterrupt:
            print("\nTerima kasih.")
            break
        except EOFError:
            break


if __name__ == "__main__":
    main()
