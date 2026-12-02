from views import kendaraan_view
from views.komponen import siapkan_halaman

ctrl = siapkan_halaman("Kendaraan", "🚘")
kendaraan_view.render(ctrl)
