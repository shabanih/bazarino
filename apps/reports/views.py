from rest_framework import generics, permissions
from .models import Report
from .serializers import ReportSerializer


class ReportListCreateView(generics.ListCreateAPIView):
    serializer_class = ReportSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Report.objects.filter(
            reporter=self.request.user
        ).select_related(
            'reporter',
            'reported_listing',
            'reported_user',
        )

    def perform_create(self, serializer):
        serializer.save(reporter=self.request.user)


