import requests

from conftest import READ_AUTH, WRITE_AUTH, graphql


def test_create_user_persists_and_can_be_read_back(base_url):
    mutation = """
      mutation CreateUser($input: CreateUserInput!) {
        createUser(input: $input) { id email role }
      }
    """
    variables = {'input': {'email': 'qa.graphql@test.invalid', 'role': 'USER'}}
    headers = {'Authorization': 'Bearer write-token'}

    created = requests.post(
        f'{base_url}/graphql', json={'query': mutation, 'variables': variables}, headers=headers, timeout=5
    ).json()
    assert 'errors' not in created
    user_id = created['data']['createUser']['id']

    query = 'query GetUser($id: ID!) { user(id: $id) { id email role } }'
    fetched = requests.post(
        f'{base_url}/graphql', json={'query': query, 'variables': {'id': user_id}}, headers=headers, timeout=5
    ).json()

    assert fetched['data']['user']['email'] == 'qa.graphql@test.invalid'
    assert fetched['data']['user']['role'] == 'USER'


def test_mutation_input_validation_uses_documented_error_contract(base_url):
    mutation = """
      mutation CreateUser($input: CreateUserInput!) {
        createUser(input: $input) { id email role }
      }
    """

    missing = graphql(base_url, mutation, {'input': {'role': 'USER'}}, WRITE_AUTH)
    assert missing['errors'][0]['extensions']['code'] == 'BAD_USER_INPUT'
    assert 'data' not in missing

    invalid = graphql(base_url, mutation, {'input': {'email': 'not-an-email', 'role': 'USER'}}, WRITE_AUTH)
    assert invalid['errors'][0]['extensions']['code'] == 'BAD_USER_INPUT'
    assert 'data' not in invalid


def test_read_only_token_cannot_execute_write_mutation(base_url):
    delete = 'mutation DeleteUser($id: ID!) { deleteUser(id: $id) { success } }'

    denied = graphql(base_url, delete, {'id': 'usr_1024'}, READ_AUTH)
    assert denied['errors'][0]['extensions']['code'] == 'FORBIDDEN'

    still_there = graphql(
        base_url,
        'query GetUser($id: ID!) { user(id: $id) { id displayName } }',
        {'id': 'usr_1024'},
        READ_AUTH,
    )
    assert still_there['data']['user']['id'] == 'usr_1024'


def test_write_token_can_delete_disposable_user(base_url):
    create = """
      mutation CreateUser($input: CreateUserInput!) {
        createUser(input: $input) { id email role }
      }
    """
    created = graphql(
        base_url,
        create,
        {'input': {'email': 'delete.me@test.invalid', 'role': 'USER'}},
        WRITE_AUTH,
    )
    user_id = created['data']['createUser']['id']

    delete = 'mutation DeleteUser($id: ID!) { deleteUser(id: $id) { success } }'
    deleted = graphql(base_url, delete, {'id': user_id}, WRITE_AUTH)
    assert deleted['data']['deleteUser']['success'] is True
