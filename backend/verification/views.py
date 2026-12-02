from drf_spectacular.utils import OpenApiParameter, extend_schema, inline_serializer
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from auth_user.validators import normalize_digits

from . import finnotech


class PostalAddressView(APIView):
    """GET /verification/postal-code/?postal_code=...: the address of a postal code, to fill the form."""

    @extend_schema(
        parameters=[OpenApiParameter('postal_code', str, required=True)],
        responses={200: inline_serializer('PostalAddress', {'postal_code': serializers.CharField(),
                                                            'address': serializers.CharField()})},
    )
    def get(self, request):
        postal_code = normalize_digits(request.query_params.get('postal_code', ''))  # ۱۲۳ -> 123
        if len(postal_code) != 10 or not postal_code.isascii() or not postal_code.isdigit():
            return Response({'detail': 'Postal code must be 10 digits.'}, status=400)
        try:
            address = finnotech.postal_address(postal_code)
        except finnotech.FinnotechError:
            return Response({'detail': 'Address service is unavailable. Try again later.'}, status=503)
        if not address:
            return Response({'detail': 'No address found for this postal code.'}, status=404)
        return Response({'postal_code': postal_code, 'address': address})
