import os
from twilio.rest import Client
import logging

def trigger_emergency_call(device_name, location_name, address, target_number):
    """
    Triggers a Twilio Voice call to a target number.
    Uses the exact same raw TwiML string approach as test_call.py (which works).
    """
    try:
        account_sid = os.environ.get('TWILIO_ACCOUNT_SID')
        auth_token = os.environ.get('TWILIO_AUTH_TOKEN')
        twilio_number = os.environ.get('TWILIO_PHONE_NUMBER')
        
        if not account_sid or not auth_token or not twilio_number:
            logging.error("Twilio credentials missing. Cannot make emergency call.")
            return False

        client = Client(account_sid, auth_token)

        # Using Gather forces Twilio to wait for you to press a key before disconnecting
        twiml = '<Response><Gather numDigits="1" timeout="10"><Say>Press any key to hear the emergency alert.</Say></Gather><Say loop="2">Emergency Alert. A gas leak or fire has been detected. Check your messages immediately for full details.</Say></Response>'
        
        print(f"[Twilio] TwiML: {twiml}")

        call = client.calls.create(
            twiml=twiml,
            to=target_number,
            from_=twilio_number
        )
        
        print(f"[Twilio] Call SID: {call.sid}, Status: {call.status}")
        return True

    except Exception as e:
        logging.error(f"Failed to trigger Twilio call: {e}")
        print(f"[Twilio] FAILED: {e}")
        return False
