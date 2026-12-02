from views import laporan_view
from views.komponen import siapkan_halaman

ctrl = siapkan_halaman("Laporan", "📊")
laporan_view.render(ctrl)
