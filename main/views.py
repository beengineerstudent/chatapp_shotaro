from django.contrib import auth
from django.shortcuts import get_object_or_404, redirect, render
from django.contrib.auth import views as auth_views
from .forms import LoginForm, SignUpForm, TalkForm, UsernameChangeForm, EmailChangeForm, IconChangeForm
from django.contrib.auth.decorators import login_required
from .models import Talk, User
from django.db.models import Q
from django.urls import reverse_lazy
from django.db.models import Max
from django.db.models.functions import Greatest, Coalesce
from django.views.generic.base import TemplateView
from django.urls import reverse_lazy
from django.views.generic.edit import DeleteView
from django.views.generic.list import ListView
from django.views.generic.detail import DetailView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic.list import ListView


def index(request):
    return render(request, "main/index.html")

def signup(request):
    if request.method == "GET":
        form = SignUpForm()
    elif request.method == "POST":
        form = SignUpForm(request.POST)
    if form.is_valid():
        form.save()

        username = form.cleaned_data["username"]
        password = form.cleaned_data["password1"]

        user = auth.authenticate(username=username, password=password)
        
    context = {"form": form}
    return render(request, "main/signup.html", context)

from django.contrib.auth import views as auth_views  # 追加
from .forms import LoginForm, SignUpForm  # LoginForm を追加
# ...
# login_view 関数を消して以下を追加
class LoginView(auth_views.LoginView):
    authentication_form = LoginForm  # ログイン用のフォームを指定
    template_name = "main/login.html"  # テンプレートを指定



@login_required
def friends(request):
    friends = User.objects.exclude(id=request.user.id).annotate(
        sent_talk__time__max=Max(
            "sent_talk__time", filter=Q(sent_talk__receiver=request.user)
        ),
        received_talk__time__max=Max(
            "received_talk__time",
            filter=Q(received_talk__sender=request.user),
        ),
        time_max=Greatest(
            "sent_talk__time__max", "received_talk__time__max"
        ),
        last_talk_time=Coalesce(
            "time_max", "sent_talk__time__max", "received_talk__time__max"
        ),
    ).order_by("-last_talk_time").values("id", "username", "last_talk_time")

    context = {"friends": friends}
    return render(request, "main/friends.html", context)

class FriendsView(LoginRequiredMixin, ListView):
    template_name = "main/friends.html"
    paginate_by = 7
    context_object_name = "friends"

    def get_queryset(self):
        queryset = User.objects.exclude(id=self.request.user.id).annotate(
            sent_talk__time__max=Max(
                "sent_talk__time",
                filter=Q(sent_talk__receiver=self.request.user),
            ),
            received_talk__time__max=Max(
                "received_talk__time",
                filter=Q(received_talk__sender=self.request.user),
            ),
            time_max=Greatest(
                "sent_talk__time__max", "received_talk__time__max"
            ),
            last_talk_time=Coalesce(
                "time_max",
                "sent_talk__time__max",
                "received_talk__time__max",
            ),
        ).order_by("-last_talk_time")("id", "username", "last_talk_time")
        return queryset

@login_required
def settings(request):
    return render(request, "main/settings.html")

@login_required
def talk_room(request, user_id):
    friend = get_object_or_404(User, id=user_id)

    talks = Talk.objects.filter(
        Q(sender=request.user, receiver=friend)
        | Q(sender=friend, receiver=request.user)
    ).order_by("time")

    if request.method == "GET":
        form = TalkForm()
    elif request.method == "POST":
        form = TalkForm(request.POST)
        if form.is_valid():
            new_talk = form.save(commit=False)
            new_talk.sender = request.user
            new_talk.receiver = friend
            new_talk.save()
            return redirect("talk_room", user_id)

    context = {
        "form": form,
        "friend": friend,
        "talks": talks,
    }
    return render(request, "main/talk_room.html", context)

@login_required
def username_change(request):
    if request.method == "GET":
        form = UsernameChangeForm(instance=request.user)
    elif request.method == "POST":
        form = UsernameChangeForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            return redirect("username_change_done")

    context = {"form": form}
    return render(request, "main/username_change.html", context)

@login_required
def username_change_done(request):
    return render(request, "main/username_change_done.html")

@login_required
def email_change(request):
    if request.method == "GET":
        form = EmailChangeForm(instance=request.user)
    elif request.method == "POST":
        form = EmailChangeForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            return redirect("email_change_done")

    context = {"form": form}
    return render(request, "main/email_change.html", context)


@login_required
def email_change_done(request):
    return render(request, "main/email_change_done.html")

class LogoutView(auth_views.LogoutView):
    pass

class PasswordChangeView(auth_views.PasswordChangeView):
    """Django 組み込みパスワード変更ビュー

    template_name : 表示するテンプレート
    success_url : 処理が成功した時のリダイレクト先
    """

    template_name = "main/password_change.html"
    success_url = reverse_lazy("password_change_done")


class PasswordChangeDoneView(auth_views.PasswordChangeDoneView):
    """Django 標準パスワード変更ビュー"""

    template_name = "main/password_change_done.html"


@login_required
def icon_change(request):
    if request.method == "GET":
        form = IconChangeForm(instance=request.user)
    elif request.method == "POST":
        form = IconChangeForm(
            request.POST, request.FILES, instance=request.user
        )
        if form.is_valid():
            form.save()
            return redirect("icon_change_done")
        
        context = {
            "form": form,
        }
        return render(request, "main/icon_change.html", context)
    

@login_required
def icon_change_done(request):
    return render(request, "main/icon_change_done.html")