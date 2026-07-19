"""联系表单路由：接收前端留言，通过 QQ SMTP 发送到站长邮箱。"""
import logging
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from fastapi import APIRouter, HTTPException

from app.config import get_settings
from app.schemas.contact import ContactRequest, ContactResponse

logger = logging.getLogger(__name__)
router = APIRouter(tags=["contact"])


def _send_via_qq_smtp(sender_name: str, sender_email: str, body: str) -> None:
    """通过 QQ SMTP 发送联系表单通知。纯同步，FastAPI 在线程池中执行。"""
    settings = get_settings()

    username = settings.smtp_username
    password = settings.smtp_password
    recipient = settings.contact_recipient or username

    if not username or not password:
        raise RuntimeError("SMTP 未配置：请在环境变量中设置 SMTP_USERNAME / SMTP_PASSWORD")

    msg = MIMEMultipart("alternative")
    msg["Subject"] = f"[博雅设计·联系表单] 来自 {sender_name or sender_email} 的留言"
    msg["From"] = username
    msg["To"] = recipient
    msg["Reply-To"] = sender_email

    html_body = f"""\
<html><body style="font-family:Segoe UI,PingFang SC,sans-serif;max-width:600px;margin:0 auto;padding:20px;">
<h2 style="color:#7BA04B;">📬 新的联系表单留言</h2>
<table style="width:100%;border-collapse:collapse;">
<tr><td style="padding:8px 0;color:#7A756A;width:80px;">称呼</td><td style="padding:8px 0;">{sender_name or "（未填）"}</td></tr>
<tr><td style="padding:8px 0;color:#7A756A;">邮箱</td><td style="padding:8px 0;">{sender_email}</td></tr>
</table>
<hr style="border:none;border-top:1px solid #D4D0C7;margin:16px 0;">
<div style="white-space:pre-wrap;line-height:1.7;">{body}</div>
<hr style="border:none;border-top:1px solid #D4D0C7;margin:16px 0;">
<p style="color:#7A756A;font-size:12px;">此邮件由博雅设计个人网站联系表单自动发送。</p>
</body></html>"""

    msg.attach(MIMEText(html_body, "html", "utf-8"))

    with smtplib.SMTP_SSL(settings.smtp_host, settings.smtp_port) as server:
        server.login(username, password)
        server.sendmail(username, [recipient], msg.as_string())


@router.post("/contact", response_model=ContactResponse)
def submit_contact(body: ContactRequest):
    """接收联系表单留言，通过 QQ SMTP 发送通知邮件。"""
    try:
        _send_via_qq_smtp(
            sender_name=body.name.strip(),
            sender_email=body.email.strip(),
            body=body.message.strip(),
        )
        return ContactResponse(success=True, message="已收到你的留言，我会尽快回复！")
    except RuntimeError as exc:
        logger.error("SMTP 配置错误: %s", exc)
        raise HTTPException(status_code=500, detail="服务器邮件服务未配置，请稍后再试。")
    except smtplib.SMTPAuthenticationError:
        logger.error("SMTP 认证失败：请检查 QQ 邮箱授权码是否正确。")
        raise HTTPException(status_code=500, detail="邮件服务认证失败，请联系站长。")
    except smtplib.SMTPException as exc:
        logger.error("SMTP 发送失败: %s", exc)
        raise HTTPException(status_code=500, detail="邮件发送失败，请稍后再试。")
