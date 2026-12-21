from rest_framework import serializers


class StudentCreateSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=50)
    password = serializers.CharField(min_length=6, max_length=128, write_only=True)
    name = serializers.CharField(max_length=100)
    email = serializers.EmailField()
    face_image = serializers.ImageField()
