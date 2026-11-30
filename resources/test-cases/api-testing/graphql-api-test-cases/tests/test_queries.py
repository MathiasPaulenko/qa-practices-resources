import requests

from conftest import READ_AUTH, SCHEMA_AUTH, WRITE_AUTH, graphql


def test_query_returns_only_requested_fields(base_url):
    query = 'query GetUser($id: ID!) { user(id: $id) { id displayName } }'
    payload = graphql(base_url, query, {'id': 'usr_1024'}, WRITE_AUTH)

    assert 'errors' not in payload
    assert set(payload['data']['user']) == {'id', 'displayName'}

    query_with_email = 'query GetUser($id: ID!) { user(id: $id) { id displayName email } }'
    payload_with_email = graphql(base_url, query_with_email, {'id': 'usr_1024'}, WRITE_AUTH)
    assert set(payload_with_email['data']['user']) == {'id', 'displayName', 'email'}


def test_variable_type_mismatch_is_rejected_before_execution(base_url):
    query = 'query GetUser($id: ID!) { user(id: $id) { id } }'

    for invalid_id in (None, {'value': 'usr_1024'}):
        payload = graphql(base_url, query, {'id': invalid_id}, READ_AUTH)
        assert payload['data']['user'] is None
        assert payload['errors'][0]['extensions']['code'] == 'BAD_USER_INPUT'


def test_deep_query_is_rejected(base_url):
    query = """
      query DeepFriends {
        user(id: "usr_1024") {
          friends { friends { friends { friends { id } } } }
        }
      }
    """
    response = requests.post(
        f'{base_url}/graphql',
        json={'query': query},
        headers={'Authorization': 'Bearer read-token'},
        timeout=5,
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload['errors'][0]['extensions']['code'] == 'QUERY_DEPTH_LIMIT'
    assert payload.get('data') in (None, {'user': None})


def test_aliases_resolve_independently(base_url):
    query = """
      query Aliases {
        first: user(id: "usr_1024") { ...UserSummary }
        second: user(id: "usr_2048") { ...UserSummary }
      }
      fragment UserSummary on User { id displayName }
    """
    payload = graphql(base_url, query, headers=READ_AUTH)

    assert payload['data']['first']['displayName'] == 'Ada Lovelace'
    assert payload['data']['second']['displayName'] == 'Grace Hopper'
    assert payload['data']['first']['id'] != payload['data']['second']['id']


def test_introspection_requires_schema_reader_identity(base_url):
    query = '{ __schema { types { name } } }'

    denied = graphql(base_url, query, headers=READ_AUTH)
    assert denied['errors'][0]['extensions']['code'] == 'FORBIDDEN'

    allowed = graphql(base_url, query, headers=SCHEMA_AUTH)
    names = {item['name'] for item in allowed['data']['__schema']['types']}
    assert {'User', 'Query', 'Mutation'} <= names


def test_field_level_authorization_returns_partial_data_safely(base_url):
    query = 'query GetUser($id: ID!) { user(id: $id) { id displayName email } }'
    payload = graphql(base_url, query, {'id': 'usr_1024'}, READ_AUTH)

    assert payload['data']['user']['id'] == 'usr_1024'
    assert payload['data']['user']['displayName'] == 'Ada Lovelace'
    assert payload['data']['user']['email'] is None
    assert payload['errors'][0]['path'] == ['user', 'email']
    assert payload['errors'][0]['extensions']['code'] == 'FORBIDDEN'
