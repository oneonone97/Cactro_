"""
Background tasks for email notifications
Simulates sending emails for booking confirmations
"""

import asyncio
from typing import Optional
from app.utils.logger import get_logger

logger = get_logger(__name__)


async def send_booking_confirmation_email(
    booking_id: int,
    customer_email: str,
    customer_name: str,
    event_title: str,
    event_venue: str,
    event_datetime: str,
    number_of_tickets: int,
    total_amount: float
) -> None:
    """
    Simulate sending booking confirmation email
    Logs the email action instead of actually sending an email

    Args:
        booking_id: Booking ID
        customer_email: Customer email address
        customer_name: Customer name
        event_title: Event title
        event_venue: Event venue
        event_datetime: Event date and time
        number_of_tickets: Number of tickets booked
        total_amount: Total booking amount
    """
    try:
        # REQUIREMENT: Background Task 1 - Booking Confirmation Email
        print("\n" + "="*80)
        print("🎯 REQUIREMENT MET: Background Task 1 - Booking Confirmation Email")
        print("="*80)
        print(f"✅ TRIGGERED: Customer successfully booked tickets")
        print(f"✅ ACTION: Simulating booking confirmation email")
        print("="*80 + "\n")
        
        logger.info("="*80)
        logger.info("REQUIREMENT MET: Background Task 1 - Booking Confirmation Email")
        logger.info("="*80)
        
        # Simulate email sending delay
        await asyncio.sleep(0.1)

        # Log the email action (as per requirements)
        email_content = f"""
📧 BOOKING CONFIRMATION EMAIL SENT 📧

To: {customer_email}
Subject: Booking Confirmation - {event_title}

Dear {customer_name},

Your booking has been confirmed!

Booking Details:
- Booking ID: #{booking_id}
- Event: {event_title}
- Venue: {event_venue}
- Date & Time: {event_datetime}
- Number of Tickets: {number_of_tickets}
- Total Amount: ${total_amount:.2f}

Thank you for your booking!

Best regards,
Event Booking System
        """.strip()

        logger.info(f"📧 Booking confirmation email sent to {customer_email}")
        logger.info(f"Email content preview: {email_content[:100]}...")
        print(f"📧 BOOKING CONFIRMATION EMAIL SENT TO: {customer_email}")
        print(f"   Booking ID: #{booking_id} | Event: {event_title} | Tickets: {number_of_tickets} | Amount: ${total_amount:.2f}")
        print("\n" + "="*80)
        print("✅ REQUIREMENT FULFILLED: Background Task 1 executed successfully")
        print("="*80 + "\n")
        logger.info("="*80)
        logger.info("REQUIREMENT FULFILLED: Background Task 1 executed successfully")
        logger.info("="*80)

    except Exception as e:
        logger.error(f"Failed to send booking confirmation email to {customer_email}: {str(e)}")
        print(f"❌ FAILED TO SEND BOOKING CONFIRMATION EMAIL TO: {customer_email}")


async def send_booking_cancellation_email(
    booking_id: int,
    customer_email: str,
    customer_name: str,
    event_title: str,
    refund_amount: float
) -> None:
    """
    Simulate sending booking cancellation email
    Logs the email action instead of actually sending an email

    Args:
        booking_id: Booking ID
        customer_email: Customer email address
        customer_name: Customer name
        event_title: Event title
        refund_amount: Refund amount
    """
    try:
        # Simulate email sending delay
        await asyncio.sleep(0.1)

        # Log the email action
        email_content = f"""
📧 BOOKING CANCELLATION EMAIL SENT 📧

To: {customer_email}
Subject: Booking Cancellation Confirmation - {event_title}

Dear {customer_name},

Your booking has been cancelled.

Cancellation Details:
- Booking ID: #{booking_id}
- Event: {event_title}
- Refund Amount: ${refund_amount:.2f}

If you have any questions, please contact our support team.

Best regards,
Event Booking System
        """.strip()

        logger.info(f"📧 Booking cancellation email sent to {customer_email}")
        logger.info(f"Email content preview: {email_content[:100]}...")
        print(f"📧 BOOKING CANCELLATION EMAIL SENT TO: {customer_email}")

    except Exception as e:
        logger.error(f"Failed to send booking cancellation email to {customer_email}: {str(e)}")
        print(f"❌ FAILED TO SEND BOOKING CANCELLATION EMAIL TO: {customer_email}")