"""SMS to the farmer about their plan: registered, approved, rejected.

Messages go out only after the database write commits, in a background thread
so the request does not wait for SMS.ir. A failed SMS is only logged: it never
breaks the request.
"""
import logging
import threading

from django.conf import settings
from django.db import transaction

from auth_user.sms import SMSError, send_template

logger = logging.getLogger(__name__)

PLAN_NAMES = {
    'investment': 'سرمایه‌گذاری',
    'bank': 'اعتبار بانکی',
    'cooperative': 'کشت تعاونی',
    'product': 'محصول',
}


def _in_background(func):
    threading.Thread(target=func, daemon=True).start()


def _send(user, template_id, kind, **params):
    if not template_id:  # template not set in .env yet
        return
    params = {'NAME': user.get_full_name() or user.username, 'PLAN': PLAN_NAMES[kind], **params}

    def send():
        try:
            send_template(user.username, template_id, params)
        except SMSError:
            logger.warning('Plan SMS to user %s was not sent', user.pk)

    transaction.on_commit(lambda: _in_background(send))


def plan_registered(user, kind):
    _send(user, settings.SMS_IR_PLAN_REGISTERED_TEMPLATE_ID, kind)


def plan_approved(user, kind, credit):
    _send(user, settings.SMS_IR_PLAN_APPROVED_TEMPLATE_ID, kind, CREDIT=f'{credit:,}')


def plan_rejected(user, kind, missing_documents):
    _send(user, settings.SMS_IR_PLAN_REJECTED_TEMPLATE_ID, kind, DOC='، '.join(missing_documents) or '-')
