"""Проверка запущенного сервиса. При ошибке код завершения равен 1."""
import requests

URL = 'http://127.0.0.1:5000/api/seances/'


def show(title, response):
    """Напечатать запрос, код ответа и сам ответ."""
    print(f'{title}\n  {response.request.method} {response.request.path_url}')
    # ответ печатается в одну строку
    text = ' '.join(response.text.split())
    print(f'  {response.status_code} {text}')


r = requests.get(URL, params={'sort': 'price', 'order': 'desc'})
print('Сортировка по цене, по убыванию')
print(' ', r.request.method, r.request.path_url)
for seance in r.json():
    print('  {id} {film}, {cinema}, {start}, {price} руб.'.format(**seance))
prices = [seance['price'] for seance in r.json()]
assert prices == sorted(prices, reverse=True)

r = requests.get(URL + 'stats')
show('Статистика', r)
assert r.json()['price']['max'] == max(prices)

new = {'film': 'Сталкер', 'cinema': 'Космос', 'start': '2026-12-29 19:00',
       'duration': 163, 'price': 300, 'seats': 50}
r = requests.post(URL, json=new)
show('Добавление', r)
assert r.status_code == 201
address = URL + str(r.json()['id'])

new['price'] = 320
r = requests.put(address, json=new)
show('Изменение всей записи (PUT)', r)
assert r.json()['price'] == 320

r = requests.patch(address, json={'seats': 49})
show('Изменение одного поля (PATCH)', r)
assert r.json()['seats'] == 49 and r.json()['price'] == 320

r = requests.patch(address, json={})
show('PATCH без полей', r)
assert r.status_code == 400

r = requests.delete(address)
show('Удаление', r)
assert r.status_code == 204

r = requests.get(address)
show('Поиск удаленного сеанса', r)
assert r.status_code == 404

new['price'] = -5
r = requests.post(URL, json=new)
show('Отрицательная цена', r)
assert r.status_code == 400
print('Все проверки пройдены')
