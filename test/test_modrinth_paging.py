import unittest
import urllib.parse
from unittest import mock

from beluvu import modrinth


def hits(n, start=0):
    return [{'project_id': f'p{start + i}', 'slug': f's{start + i}', 'title': f'T{start + i}',
             'versions': ['1.21.1'], 'categories': ['fabric']} for i in range(n)]


class FakeModrinth:
    """Имитирует поиск Modrinth: total_hits и срез по offset/limit."""

    def __init__(self, total):
        self.total = total
        self.offsets = []

    def __call__(self, url, timeout=30):
        qs = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
        offset, limit = int(qs['offset'][0]), int(qs['limit'][0])
        self.offsets.append(offset)
        n = max(0, min(limit, self.total - offset))
        return {'hits': hits(n, start=offset), 'total_hits': self.total}


class SearchPageTest(unittest.TestCase):
    def test_counts_pages_and_returns_items(self):
        fake = FakeModrinth(total=45)
        with mock.patch.object(modrinth, 'fetch_json', side_effect=fake):
            r = modrinth.search_page('mod', page=1)
        self.assertEqual((r['total'], r['pages'], r['page'], r['perPage']), (45, 3, 1, 20))
        self.assertEqual(len(r['items']), 20)
        self.assertEqual(fake.offsets, [0])

    def test_second_page_uses_offset(self):
        fake = FakeModrinth(total=45)
        with mock.patch.object(modrinth, 'fetch_json', side_effect=fake):
            r = modrinth.search_page('mod', page=3)
        self.assertEqual(fake.offsets, [40])
        self.assertEqual(len(r['items']), 5)
        self.assertEqual(r['items'][0]['id'], 'p40')

    def test_page_past_end_shows_last(self):
        fake = FakeModrinth(total=45)
        with mock.patch.object(modrinth, 'fetch_json', side_effect=fake):
            r = modrinth.search_page('mod', page=99)
        self.assertEqual(r['page'], 3)
        self.assertEqual(fake.offsets, [98 * 20, 40])   # сначала запрос за концом, потом последняя страница
        self.assertEqual(len(r['items']), 5)

    def test_empty_result(self):
        with mock.patch.object(modrinth, 'fetch_json', side_effect=FakeModrinth(total=0)):
            r = modrinth.search_page('modpack', page=1)
        self.assertEqual((r['items'], r['total'], r['pages'], r['page']), ([], 0, 1, 1))

    def test_bad_page_becomes_first(self):
        fake = FakeModrinth(total=45)
        with mock.patch.object(modrinth, 'fetch_json', side_effect=fake):
            r = modrinth.search_page('mod', page='abc')
        self.assertEqual(r['page'], 1)
        self.assertEqual(fake.offsets, [0])

    def test_vanilla_mods_do_not_fetch(self):
        with mock.patch.object(modrinth, 'fetch_json', side_effect=AssertionError('не должно быть запроса')):
            r = modrinth.search_page('mod', loader='vanilla', page=2)
        self.assertEqual(r['items'], [])

    def test_old_search_keeps_list_shape(self):
        with mock.patch.object(modrinth, 'fetch_json', side_effect=FakeModrinth(total=3)):
            items = modrinth.search('mod')
        self.assertIsInstance(items, list)
        self.assertEqual(items[0]['title'], 'T0')


if __name__ == '__main__':
    unittest.main()
