from pathlib import Path

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

from finance.views import FinanceFileView

urlpatterns = [
    path('admin/', admin.site.urls),
    path('auth/', include('auth_user.urls')),
    path('shop/', include('shop.urls')),
    path('finance/', include('finance.urls')),
    path('verification/', include('verification.urls')),
    path('media/finance/<path:path>', FinanceFileView.as_view(), name='finance-file'),
    path('schema/', SpectacularAPIView.as_view(), name='schema'),
    path('docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
]

urlpatterns += static(
    f'{settings.MEDIA_URL}shop/products/',
    document_root=Path(settings.MEDIA_ROOT) / 'shop' / 'products',
)
