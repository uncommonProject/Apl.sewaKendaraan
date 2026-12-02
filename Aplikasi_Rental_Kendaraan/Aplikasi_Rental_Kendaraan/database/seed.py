"""Data awal kendaraan (disimpan di list pada memori)."""

from models.kendaraan import Mobil, Motor


def data_awal():
    return [
        Mobil("G 1234 AB", "Toyota Avanza", 300000, 7),
        Mobil("G 5678 CD", "Honda Brio", 250000, 5),
        Motor("G 1111 EF", "Honda Beat", 80000, 110),
        Motor("G 2222 GH", "Yamaha NMAX", 120000, 155),
    ]
