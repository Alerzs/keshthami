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

# Public product images. In production nginx also serves /media/; this keeps
# local/runserver and direct backend access working when DEBUG is off.
urlpatterns += static(
    f'{settings.MEDIA_URL}shop/products/',
    document_root=Path(settings.MEDIA_ROOT) / 'shop' / 'products',
)
if not settings.DEBUG:
    from django.urls import re_path
    from django.views.static import serve

    urlpatterns += [
        re_path(
            r'^media/shop/products/(?P<path>.*)$',
            serve,
            {'document_root': Path(settings.MEDIA_ROOT) / 'shop' / 'products'},
        ),
    ]
