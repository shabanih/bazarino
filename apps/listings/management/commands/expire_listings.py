from django.core.management.base import BaseCommand
from django.utils import timezone
from django.db import transaction

from apps.listings.models import Listing, ListingStatusHistory
from apps.notifications.models import Notification


class Command(BaseCommand):
    help = 'Expire listings whose expiration date has passed'

    def handle(self, *args, **options):
        now = timezone.now()

        expired_listings = Listing.objects.filter(
            status=Listing.Status.PUBLISHED,
            expires_at__isnull=False,
            expires_at__lte=now,
        )

        expired_count = 0

        for listing in expired_listings.iterator():
            with transaction.atomic():
                updated = Listing.objects.filter(
                    pk=listing.pk,
                    status=Listing.Status.PUBLISHED,
                    expires_at__lte=now,
                ).update(
                    status=Listing.Status.EXPIRED,
                    updated_at=now,
                )

                if not updated:
                    continue

                ListingStatusHistory.objects.create(
                    listing=listing,
                    changed_by=None,
                    old_status=Listing.Status.PUBLISHED,
                    new_status=Listing.Status.EXPIRED,
                    description='انقضای خودکار آگهی پس از پایان مهلت ۳۰ روزه انتشار'
                )

                Notification.objects.create(
                    user=listing.seller,
                    notification_type='listing_expired',
                    title='آگهی منقضی شد',
                    message=(
                        f'مهلت انتشار آگهی «{listing.title}» به پایان رسیده است.'
                    ),
                    related_listing=listing,
                )

                expired_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f'{expired_count} listing(s) expired successfully.'
            )
        )