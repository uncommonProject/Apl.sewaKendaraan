from views import pelanggan_view
from views.komponen import siapkan_halaman

ctrl = siapkan_halaman("Pelanggan", "👤")
pelanggan_view.render(ctrl)
