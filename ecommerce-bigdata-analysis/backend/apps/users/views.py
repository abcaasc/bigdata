# -*- coding: utf-8 -*-
"""
用户模块视图。
提供用户的增删改查、注册、登录等接口。
"""

from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from .models import UserProfile, UserActivityLog
from .serializers import (
    UserSerializer,
    UserProfileSerializer,
    LoginSerializer,
    UserActivityLogSerializer,
)


class UserViewSet(viewsets.ModelViewSet):
    """
    用户管理视图集。
    提供标准的CRUD操作：
      - GET /api/users/           : 用户列表
      - POST /api/users/          : 创建用户
      - GET /api/users/{id}/      : 用户详情
      - PUT /api/users/{id}/      : 更新用户
      - DELETE /api/users/{id}/   : 删除用户
    """
    permission_classes = [permissions.AllowAny]
    queryset = UserProfile.objects.all()
    serializer_class = UserProfileSerializer
    search_fields = ['username', 'email', 'phone', 'department']
    ordering_fields = ['id', 'username', 'date_joined']

    def get_serializer_class(self):
        """列表和详情接口使用只读序列化器（不暴露密码）"""
        if self.action in ('list', 'retrieve'):
            return UserSerializer
        return UserProfileSerializer

    def perform_create(self, serializer):
        """创建用户后记录日志"""
        user = serializer.save()
        UserActivityLog.objects.create(
            user=user,
            action='register',
            detail=f'用户 {user.username} 注册成功'
        )


class UserRegisterView(APIView):
    """
    用户注册视图。
    允许匿名用户注册新账户。
    """
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        """处理注册请求"""
        serializer = UserProfileSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            # 生成JWT令牌
            refresh = RefreshToken.for_user(user)
            return Response({
                'user': UserSerializer(user).data,
                'refresh': str(refresh),
                'access': str(refresh.access_token),
                'message': '注册成功'
            }, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class UserLoginView(APIView):
    """
    用户登录视图。
    验证用户凭据并返回JWT令牌。
    """
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        """处理登录请求"""
        serializer = LoginSerializer(data=request.data, context={'request': request})
        if serializer.is_valid():
            user = serializer.validated_data['user']
            # 生成JWT令牌
            refresh = RefreshToken.for_user(user)
            # 记录登录日志
            user_agent = request.META.get('HTTP_USER_AGENT', '')
            device = 'Mobile' if any(k in user_agent for k in ['Mobile', 'Android', 'iPhone']) else 'Desktop'
            UserActivityLog.objects.create(
                user=user,
                action='login',
                ip_address=request.META.get('REMOTE_ADDR'),
                user_agent=user_agent[:500],
                device=device,
                detail=f'用户 {user.username} 登录成功'
            )
            return Response({
                'user': UserSerializer(user).data,
                'refresh': str(refresh),
                'access': str(refresh.access_token),
                'message': '登录成功'
            })
        return Response(serializer.errors, status=status.HTTP_401_UNAUTHORIZED)
