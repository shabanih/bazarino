from rest_framework import serializers
from .models import Report


class ReportSerializer(serializers.ModelSerializer):

    reporter = serializers.PrimaryKeyRelatedField(
        read_only=True
    )

    reporter_phone = serializers.CharField(
        source='reporter.phone_number',
        read_only=True
    )

    reported_listing_title = serializers.CharField(
        source='reported_listing.title',
        read_only=True
    )

    reported_user_phone = serializers.CharField(
        source='reported_user.phone_number',
        read_only=True
    )

    reason_display = serializers.CharField(
        source='get_reason_display',
        read_only=True
    )

    status_display = serializers.CharField(
        source='get_status_display',
        read_only=True
    )

    class Meta:
        model = Report
        fields = [
            'id',
            'reporter',
            'reporter_phone',
            'reported_listing',
            'reported_listing_title',
            'reported_user',
            'reported_user_phone',
            'reason',
            'reason_display',
            'description',
            'status',
            'status_display',
            'admin_note',
            'created_at',
            'updated_at',
        ]

        read_only_fields = [
            'id',
            'reporter',
            'status',
            'admin_note',
            'created_at',
            'updated_at',
        ]

    def validate(self, attrs):
        reported_listing = attrs.get('reported_listing')
        reported_user = attrs.get('reported_user')

        if bool(reported_listing) == bool(reported_user):
            raise serializers.ValidationError(
                'گزارش باید مربوط به یک آگهی یا یک کاربر باشد.'
            )

        request = self.context.get('request')

        if request and request.user.is_authenticated:

            if reported_user and reported_user.id == request.user.id:
                raise serializers.ValidationError(
                    'نمی‌توانید خودتان را گزارش کنید.'
                )

            if reported_listing and reported_listing.seller_id == request.user.id:
                raise serializers.ValidationError(
                    'نمی‌توانید آگهی خودتان را گزارش کنید.'
                )

        if request and request.user.is_authenticated:

            duplicate_report = Report.objects.filter(
                reporter=request.user,
                reported_listing=reported_listing,
            ).exists() if reported_listing else Report.objects.filter(
                reporter=request.user,
                reported_user=reported_user,
            ).exists()

            if duplicate_report:
                raise serializers.ValidationError(
                    'شما قبلاً این مورد را گزارش کرده‌اید.'
                )

        return attrs