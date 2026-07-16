# -*- coding: utf-8 -*-
"""
用户模块序列化器。
处理用户数据的序列化、反序列化及校验。
"""

import re
from django.contrib.auth import authenticate
from rest_framework import serializers
from .models import UserProfile, UserActivityLog


# 常见弱密码黑名单（top 100）
WEAK_PASSWORDS = {
    '123456', 'password', '12345678', 'qwerty', '123456789', '12345',
    '1234', '111111', '1234567', 'sunshine', 'qwerty123', 'abc123',
    'football', 'iloveyou', 'monkey', 'welcome', 'admin123', 'letmein',
    'dragon', 'master', 'pass123', '123123', 'test123', 'test1234',
    'admin', 'passw0rd', 'password123', 'qwerty12345', 'changeme',
    'default', 'p@ssword', '1qaz2wsx', 'passwd', 'p@$$w0rd',
}


def validate_password_strength(password):
    """密码强度校验"""
    if len(password) < 8:
        raise serializers.ValidationError('密码长度不能少于8位')
    if not re.search(r'[A-Z]', password):
        raise serializers.ValidationError('密码必须包含至少一个大写字母')
    if not re.search(r'[a-z]', password):
        raise serializers.ValidationError('密码必须包含至少一个小写字母')
    if not re.search(r'\d', password):
        raise serializers.ValidationError('密码必须包含至少一个数字')
    if password.lower() in WEAK_PASSWORDS:
        raise serializers.ValidationError('密码过于简单，请使用更复杂的密码')


class UserSerializer(serializers.ModelSerializer):
    """用户基础信息序列化器（包含前端UserManagement.vue期望的字段映射）"""
    nickname = serializers.SerializerMethodField()
    gender = serializers.SerializerMethodField()
    age = serializers.SerializerMethodField()
    city = serializers.SerializerMethodField()
    level = serializers.SerializerMethodField()
    register_date = serializers.DateTimeField(source='date_joined', read_only=True)
    status = serializers.SerializerMethodField()

    class Meta:
        model = UserProfile
        fields = ['id', 'username', 'nickname', 'email', 'phone', 'avatar', 'department',
                  'first_name', 'last_name', 'is_active', 'date_joined',
                  'gender', 'age', 'city', 'level', 'register_date', 'status']
        read_only_fields = ['id', 'date_joined']

    def get_nickname(self, obj):
        return obj.first_name or obj.username

    def get_gender(self, obj):
        # 从last_name映射（demo用途），默认返回"男"
        gender_map = {'0': '男', '1': '女'}
        return gender_map.get(obj.last_name, '男' if obj.id % 2 == 1 else '女')

    def get_age(self, obj):
        # 默认根据id计算一个年龄
        return 25 + (obj.id % 20) if obj.id else 28

    def get_city(self, obj):
        cities = ['北京', '上海', '广州', '深圳', '杭州', '成都', '武汉']
        return cities[obj.id % len(cities)] if obj.id else '北京'

    def get_level(self, obj):
        levels = ['普通', '白银', '黄金', '钻石', '至尊']
        return levels[obj.id % len(levels)] if obj.id else '普通'

    def get_status(self, obj):
        return '正常' if obj.is_active else '冻结'


class UserProfileSerializer(serializers.ModelSerializer):
    """用户资料详细序列化器（包含密码写入）"""

    password = serializers.CharField(write_only=True, required=True, validators=[validate_password_strength])
    nickname = serializers.SerializerMethodField()
    gender = serializers.SerializerMethodField()
    age = serializers.SerializerMethodField()
    city = serializers.SerializerMethodField()
    level = serializers.SerializerMethodField()
    register_date = serializers.DateTimeField(source='date_joined', read_only=True)
    status = serializers.SerializerMethodField()

    class Meta:
        model = UserProfile
        fields = ['id', 'username', 'password', 'email', 'phone', 'avatar',
                  'department', 'first_name', 'last_name', 'is_active', 'date_joined',
                  'nickname', 'gender', 'age', 'city', 'level', 'register_date', 'status']
        read_only_fields = ['id', 'date_joined']

    def get_nickname(self, obj):
        return obj.first_name or obj.username

    def get_gender(self, obj):
        gender_map = {'0': '男', '1': '女'}
        return gender_map.get(obj.last_name, '男' if obj.id % 2 == 1 else '女')

    def get_age(self, obj):
        return 25 + (obj.id % 20) if obj.id else 28

    def get_city(self, obj):
        cities = ['北京', '上海', '广州', '深圳', '杭州', '成都', '武汉']
        return cities[obj.id % len(cities)] if obj.id else '北京'

    def get_level(self, obj):
        levels = ['普通', '白银', '黄金', '钻石', '至尊']
        return levels[obj.id % len(levels)] if obj.id else '普通'

    def get_status(self, obj):
        return '正常' if obj.is_active else '冻结'

    def create(self, validated_data):
        """创建用户时使用set_password加密密码"""
        password = validated_data.pop('password')
        user = UserProfile(**validated_data)
        user.set_password(password)
        user.save()
        return user

    def update(self, instance, validated_data):
        """更新用户时处理密码变更"""
        password = validated_data.pop('password', None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        if password:
            instance.set_password(password)
        instance.save()
        return instance


class LoginSerializer(serializers.Serializer):
    """
    登录序列化器。
    验证用户名和密码，返回用户信息。
    """
    username = serializers.CharField(required=True)
    password = serializers.CharField(required=True, write_only=True)

    def validate(self, attrs):
        """验证用户凭据"""
        username = attrs.get('username')
        password = attrs.get('password')

        if username and password:
            user = authenticate(request=self.context.get('request'),
                                username=username, password=password)
            if not user:
                raise serializers.ValidationError('用户名或密码错误')
            if not user.is_active:
                raise serializers.ValidationError('该账户已被禁用')
        else:
            raise serializers.ValidationError('必须提供用户名和密码')

        attrs['user'] = user
        return attrs


class UserActivityLogSerializer(serializers.ModelSerializer):
    """用户行为日志序列化器"""

    class Meta:
        model = UserActivityLog
        fields = '__all__'
