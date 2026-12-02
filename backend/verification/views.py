from django.db import transaction
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle
from rest_framework.views import APIView

from auth_user.models import User
from auth_user.serializers import UserSerializer

from . import finnotech
from .serializers import IdentitySerializer


class IdentityThrottle(UserRateThrottle):
    rate = '10/day'  # every attempt costs paid Finnotech calls


class IdentityView(APIView):
    """POST /verification/identity/: check the user's identity with Finnotech and mark the account verified.

    Nothing is saved unless every check passes. The financial record (MACNA) is saved
    with it; having no record does not stop verification.
    """
    throttle_classes = [IdentityThrottle]

    @extend_schema(summary='Verify identity (Shahkar, legal name, postal address, MACNA) and mark the account verified.',
                   request=IdentitySerializer, responses={200: UserSerializer})
    def post(self, request):
        if request.user.is_verified:  # identity is set once; avoids paid Finnotech calls
            return Response({'detail': 'This account is already verified.'}, status=400)
        serializer = IdentitySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        national_code, postal_code, birth_date = data['national_code'], data['postal_code'], data['birth_date']
        mobile = request.user.username

        if User.objects.filter(national_code=national_code).exclude(pk=request.user.pk).exists():
            return Response({'detail': 'This national code belongs to another account.'}, status=400)
        try:
            if not finnotech.shahkar_matches(mobile, national_code):
                return Response({'detail': 'This mobile number is not registered to this national code.'}, status=400)
            name = finnotech.legal_name(national_code, birth_date.strftime('%Y/%m/%d'))
            if not name:
                return Response({'detail': 'No person found with this national code and birth date.'}, status=400)
            address = finnotech.postal_address(postal_code)
            if not address:
                return Response({'detail': 'No address found for this postal code.'}, status=400)
            macna = finnotech.macna_inquiry(national_code)  # financial record; None if there is none
        except finnotech.FinnotechError:
            return Response({'detail': 'Verification service is unavailable. Try again later.'}, status=503)

        with transaction.atomic():
            user = User.objects.select_for_update().get(pk=request.user.pk)
            if user.username != mobile:  # the mobile changed while Finnotech was checking the old one
                return Response({'detail': 'Your mobile number changed. Try again.'}, status=400)
            user.national_code, user.postal_code, user.address = national_code, postal_code, address
            user.first_name, user.last_name = name
            user.birth_date = birth_date.togregorian()
            user.macna = macna
            user.is_verified, user.verified_at = True, timezone.now()
            user.save()
        return Response(UserSerializer(user).data)
