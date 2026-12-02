from views import sewa_view
from views.komponen import siapkan_halaman

ctrl = siapkan_halaman("Sewa Kendaraan", "🔑")
sewa_view.render(ctrl)
