"""
Standalone Twilio Voice Call Test
This script directly tests the Twilio API to make sure your credentials
and geo-permissions are set up correctly. It does NOT go through Flask.
"""
import os
from dotenv import load_dotenv
load_dotenv('apis.env')

from twilio.rest import Client

# --- Configuration ---
TWILIO_SID = os.environ.get('TWILIO_ACCOUNT_SID')
TWILIO_TOKEN = os.environ.get('TWILIO_AUTH_TOKEN')
TWILIO_NUMBER = os.environ.get('TWILIO_PHONE_NUMBER')
TARGET_NUMBER = "+918248059760"  # Your phone number

print("=" * 50)
print("  Twilio Voice Call Test")
print("=" * 50)
print(f"  Account SID : {TWILIO_SID}")
print(f"  Auth Token  : {TWILIO_TOKEN[:6]}...{TWILIO_TOKEN[-4:]}" if TWILIO_TOKEN else "  Auth Token  : MISSING!")
print(f"  From Number : {TWILIO_NUMBER}")
print(f"  To Number   : {TARGET_NUMBER}")
print("=" * 50)

if not TWILIO_SID or not TWILIO_TOKEN or not TWILIO_NUMBER:
    print("\n[ERROR] One or more Twilio credentials are missing from apis.env!")
    print("Make sure apis.env has TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, and TWILIO_PHONE_NUMBER")
    exit(1)

try:
    client = Client(TWILIO_SID, TWILIO_TOKEN)
    # Using Gather forces Twilio to wait for you to press a key before disconnecting
    twiml_message = '<Response><Gather numDigits="1" timeout="10"><Say>Press any key to hear the emergency alert.</Say></Gather><Say loop="2">Test is successful Y G, you are rocking it!</Say></Response>'
    
    print("\n[*] Initiating call...")
    call = client.calls.create(
        twiml=twiml_message,
        to=TARGET_NUMBER,
        from_=TWILIO_NUMBER
    )
    
    print(f"[✓] Call initiated successfully!")
    print(f"    Call SID: {call.sid}")
    print(f"    Status : {call.status}")
    print(f"\nYour phone should ring any moment now!")

except Exception as e:
    print(f"\n[✗] CALL FAILED!")
    print(f"    Error: {e}")
    print(f"\n--- Troubleshooting ---")
    print(f"1. Go to Twilio Console -> Voice -> Settings -> Geo Permissions")
    print(f"   Make sure 'India' is checked ✓")
    print(f"2. Go to Phone Numbers -> Manage -> Verified Caller IDs")
    print(f"   Make sure {TARGET_NUMBER} is verified")
    print(f"3. Check that your Twilio trial balance is not $0.00")
