import re
from django.db.models import Q


def search_words(queryset, text, fields):
    for word in text.split()[:12]:
        condition = Q()
        for field in fields:
            condition |= Q(**{field + "__iregex": re.escape(word[:100])})
        queryset = queryset.filter(condition)
    return queryset
