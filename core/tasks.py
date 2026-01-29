from celery import shared_task
from django.utils import timezone
from core.models import Post


@shared_task
def publish_post(post_id):
    try:
        print(timezone.now())
        updated = Post.objects.filter(id=post_id).update(
            is_published=True,
            published_at=timezone.now()
        )
        if updated:
            return f"Post {post_id} published successfully"
        else:
            return f"Post {post_id} does not exist"
    except Exception as e:
        return f"Error publishing post {post_id}: {str(e)}"
