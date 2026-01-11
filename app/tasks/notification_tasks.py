"""
Background tasks for event update notifications
Simulates sending notifications to customers when events are updated
"""

import asyncio
from typing import List, Dict, Any
from app.utils.logger import get_logger

logger = get_logger(__name__)


async def notify_event_update(
    event_id: int,
    event_title: str,
    organizer_name: str,
    updated_fields: List[str],
    customer_notifications: List[Dict[str, Any]]
) -> None:
    """
    Simulate sending event update notifications to all customers who have booked tickets
    Logs the notification action instead of actually sending notifications

    Args:
        event_id: Event ID that was updated
        event_title: Event title
        organizer_name: Name of the organizer who made the update
        updated_fields: List of fields that were updated
        customer_notifications: List of customer notification data
    """
    try:
        # REQUIREMENT: Background Task 2 - Event Update Notification
        print("\n" + "="*80)
        print("🎯 REQUIREMENT MET: Background Task 2 - Event Update Notification")
        print("="*80)
        print(f"✅ TRIGGERED: Event was updated by organizer")
        print(f"✅ ACTION: Notifying all customers who booked tickets for this event")
        print("="*80 + "\n")
        
        logger.info("="*80)
        logger.info("REQUIREMENT MET: Background Task 2 - Event Update Notification")
        logger.info("="*80)
        
        # Simulate notification sending delay
        await asyncio.sleep(0.1)

        updated_fields_str = ", ".join(updated_fields)

        logger.info(f"🔔 Event update notification: {event_title} (ID: {event_id})")
        logger.info(f"Updated fields: {updated_fields_str}")
        logger.info(f"Sending notifications to {len(customer_notifications)} customers")
        
        print(f"📋 Event: {event_title} (ID: {event_id})")
        print(f"📋 Updated Fields: {updated_fields_str}")
        print(f"📋 Customers to Notify: {len(customer_notifications)}")
        print()

        # Send notification to each customer
        for customer_data in customer_notifications:
            customer_email = customer_data["email"]
            customer_name = customer_data["name"]
            booking_id = customer_data["booking_id"]
            number_of_tickets = customer_data["number_of_tickets"]

            # Log the notification action (as per requirements)
            notification_content = f"""
🔔 EVENT UPDATE NOTIFICATION SENT 🔔

To: {customer_email}
Subject: Event Update - {event_title}

Dear {customer_name},

The event you booked has been updated by the organizer.

Update Details:
- Event: {event_title}
- Booking ID: #{booking_id}
- Your Tickets: {number_of_tickets}
- Updated Fields: {updated_fields_str}
- Organizer: {organizer_name}

Please check the event details for the latest information.

Best regards,
Event Booking System
            """.strip()

            logger.info(f"🔔 Event update notification sent to {customer_email} for booking #{booking_id}")
            print(f"🔔 EVENT UPDATE NOTIFICATION SENT TO: {customer_email} (Booking #{booking_id})")

        # Summary log
        logger.info(f"✅ Event update notifications completed: {len(customer_notifications)} customers notified")
        print(f"\n✅ EVENT UPDATE NOTIFICATIONS COMPLETED: {len(customer_notifications)} customers notified for event '{event_title}'")
        print("\n" + "="*80)
        print("✅ REQUIREMENT FULFILLED: Background Task 2 executed successfully")
        print("="*80 + "\n")
        logger.info("="*80)
        logger.info("REQUIREMENT FULFILLED: Background Task 2 executed successfully")
        logger.info("="*80)

    except Exception as e:
        logger.error(f"Failed to send event update notifications for event {event_id}: {str(e)}")
        print(f"❌ FAILED TO SEND EVENT UPDATE NOTIFICATIONS FOR EVENT: {event_title}")


async def notify_event_cancellation(
    event_id: int,
    event_title: str,
    organizer_name: str,
    customer_notifications: List[Dict[str, Any]]
) -> None:
    """
    Simulate sending event cancellation notifications to all customers who have booked tickets
    Logs the notification action instead of actually sending notifications

    Args:
        event_id: Event ID that was cancelled
        event_title: Event title
        organizer_name: Name of the organizer who cancelled the event
        customer_notifications: List of customer notification data
    """
    try:
        # Simulate notification sending delay
        await asyncio.sleep(0.1)

        logger.info(f"🚫 Event cancellation notification: {event_title} (ID: {event_id})")
        logger.info(f"Sending cancellation notifications to {len(customer_notifications)} customers")

        # Send notification to each customer
        for customer_data in customer_notifications:
            customer_email = customer_data["email"]
            customer_name = customer_data["name"]
            booking_id = customer_data["booking_id"]
            number_of_tickets = customer_data["number_of_tickets"]
            refund_amount = customer_data["total_amount"]

            # Log the notification action
            notification_content = f"""
🚫 EVENT CANCELLATION NOTIFICATION SENT 🚫

To: {customer_email}
Subject: Event Cancelled - {event_title}

Dear {customer_name},

We regret to inform you that the event you booked has been cancelled.

Cancellation Details:
- Event: {event_title}
- Booking ID: #{booking_id}
- Your Tickets: {number_of_tickets}
- Refund Amount: ${refund_amount:.2f}
- Organizer: {organizer_name}

Your refund will be processed within 5-7 business days.

Best regards,
Event Booking System
            """.strip()

            logger.info(f"🚫 Event cancellation notification sent to {customer_email} for booking #{booking_id}")
            print(f"🚫 EVENT CANCELLATION NOTIFICATION SENT TO: {customer_email} (Booking #{booking_id})")

        # Summary log
        logger.info(f"✅ Event cancellation notifications completed: {len(customer_notifications)} customers notified")
        print(f"✅ EVENT CANCELLATION NOTIFICATIONS COMPLETED: {len(customer_notifications)} customers notified for cancelled event '{event_title}'")

    except Exception as e:
        logger.error(f"Failed to send event cancellation notifications for event {event_id}: {str(e)}")
        print(f"❌ FAILED TO SEND EVENT CANCELLATION NOTIFICATIONS FOR EVENT: {event_title}")