from rest_framework import serializers
from .models import Dataset, ImportTask, FieldMapping, AnalysisReport


class DatasetListSerializer(serializers.ModelSerializer):
    domain_display = serializers.CharField(source='get_domain_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = Dataset
        fields = ['id', 'name', 'domain', 'domain_display', 'file_type', 'row_count',
                  'column_count', 'quality_score', 'status', 'status_display',
                  'tags', 'description', 'created_at', 'updated_at']


class DatasetDetailSerializer(serializers.ModelSerializer):
    class Meta:
        model = Dataset
        fields = '__all__'


class ImportTaskSerializer(serializers.ModelSerializer):
    status_display = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = ImportTask
        fields = '__all__'


class FieldMappingSerializer(serializers.ModelSerializer):
    class Meta:
        model = FieldMapping
        fields = '__all__'


class UploadSerializer(serializers.Serializer):
    file = serializers.FileField()
    name = serializers.CharField(required=False, allow_blank=True)


class PreviewSerializer(serializers.Serializer):
    file_path = serializers.CharField()
    file_type = serializers.CharField()
    rows = serializers.IntegerField(default=100, required=False)


class ConfirmImportSerializer(serializers.Serializer):
    task_id = serializers.IntegerField()
    domain = serializers.CharField(default='general', required=False)
    field_mappings = serializers.ListField(child=serializers.DictField(), required=False)


class AnalysisReportListSerializer(serializers.ModelSerializer):
    domain_display = serializers.SerializerMethodField()
    status_display = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = AnalysisReport
        fields = ['id', 'dataset', 'domain', 'domain_display', 'title', 'summary',
                  'quality_score', 'status', 'status_display', 'created_at']

    def get_domain_display(self, obj):
        return dict(AnalysisReport.STATUS_CHOICES).get(obj.domain, obj.domain)


class AnalysisReportDetailSerializer(serializers.ModelSerializer):
    class Meta:
        model = AnalysisReport
        fields = '__all__'
