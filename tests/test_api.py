def add_book(client, isbn='111', title='Python Basics', copies=1):
    response = client.post(
        '/api/v1/books', json={'isbn': isbn, 'title': title, 'author': 'A. Writer', 'copies': copies}
    )
    assert response.status_code == 201
    return response.json()


def add_member(client, name='Asha', email='asha@example.com'):
    response = client.post('/api/v1/members', json={'name': name, 'email': email})
    assert response.status_code == 201
    return response.json()


def issue(client, book_id, member_id, issued_on=None):
    body = {'book_id': book_id, 'member_id': member_id}
    if issued_on:
        body['issued_on'] = issued_on
    return client.post('/api/v1/loans/issue', json=body)


def test_health(client):
    assert client.get('/health').json() == {'status': 'ok'}


def test_add_and_search_books(client):
    add_book(client, '111', 'Python Basics')
    add_book(client, '222', 'Docker Handbook')
    assert len(client.get('/api/v1/books').json()) == 2
    found = client.get('/api/v1/books', params={'search': 'Docker'}).json()
    assert [b['title'] for b in found] == ['Docker Handbook']


def test_duplicates_are_rejected(client):
    add_book(client)
    add_member(client)
    book = {'isbn': '111', 'title': 'x', 'author': 'y', 'copies': 1}
    assert client.post('/api/v1/books', json=book).status_code == 409
    member = {'name': 'Other', 'email': 'asha@example.com'}
    assert client.post('/api/v1/members', json=member).status_code == 409


def test_issue_sets_due_date_and_availability(client):
    book = add_book(client, copies=2)
    member = add_member(client)
    loan = issue(client, book['id'], member['id'], '2026-12-01')
    assert loan.status_code == 201
    assert loan.json()['due_on'] == '2026-12-15'
    assert client.get(f"/api/v1/books/{book['id']}").json()['available'] == 1


def test_no_copy_left(client):
    book = add_book(client, copies=1)
    asha = add_member(client, 'Asha', 'a@example.com')
    bala = add_member(client, 'Bala', 'b@example.com')
    assert issue(client, book['id'], asha['id']).status_code == 201
    assert issue(client, book['id'], bala['id']).status_code == 409


def test_member_limit_is_three(client):
    member = add_member(client)
    for number in range(3):
        book = add_book(client, isbn=str(number), title=f'Book {number}')
        assert issue(client, book['id'], member['id']).status_code == 201
    fourth = add_book(client, isbn='9', title='Book 9')
    assert issue(client, fourth['id'], member['id']).status_code == 409


def test_return_on_time_has_no_fine(client):
    book = add_book(client)
    member = add_member(client)
    loan = issue(client, book['id'], member['id'], '2026-12-01').json()
    done = client.post(f"/api/v1/loans/{loan['id']}/return", params={'returned_on': '2026-12-10'})
    assert done.status_code == 200
    assert done.json()['fine'] == 0
    assert client.get(f"/api/v1/books/{book['id']}").json()['available'] == 1


def test_late_return_has_a_fine(client):
    book = add_book(client)
    member = add_member(client)
    loan = issue(client, book['id'], member['id'], '2026-12-01').json()
    done = client.post(f"/api/v1/loans/{loan['id']}/return", params={'returned_on': '2026-12-20'})
    assert done.json()['fine'] == 10  # 5 days late x 2


def test_cannot_return_twice_and_unknown_ids(client):
    book = add_book(client)
    member = add_member(client)
    loan = issue(client, book['id'], member['id']).json()
    assert client.post(f"/api/v1/loans/{loan['id']}/return").status_code == 200
    assert client.post(f"/api/v1/loans/{loan['id']}/return").status_code == 409
    assert issue(client, 999, member['id']).status_code == 404
    assert client.post('/api/v1/loans/999/return').status_code == 404


def test_active_loans_and_member_history(client):
    book1 = add_book(client, '1', 'One')
    book2 = add_book(client, '2', 'Two')
    member = add_member(client)
    first = issue(client, book1['id'], member['id']).json()
    issue(client, book2['id'], member['id'])
    client.post(f"/api/v1/loans/{first['id']}/return")
    assert len(client.get('/api/v1/loans', params={'active': True}).json()) == 1
    assert len(client.get(f"/api/v1/members/{member['id']}/loans").json()) == 2
