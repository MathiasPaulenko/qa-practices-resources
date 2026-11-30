import asyncio
import json

import requests
import websockets


async def test_update_user_emits_subscription_event(base_url, ws_url):
    async with websockets.connect(ws_url, subprotocols=['graphql-transport-ws']) as ws:
        await ws.send(json.dumps({'type': 'connection_init'}))
        assert json.loads(await ws.recv())['type'] == 'connection_ack'

        await ws.send(json.dumps({
            'id': 'sub-1',
            'type': 'subscribe',
            'payload': {'query': 'subscription { userUpdated { id displayName version } }'},
        }))

        mutation = 'mutation { updateUser(id: "usr_1024", input: {displayName: "QA updated"}) { id version } }'
        requests.post(
            f'{base_url}/graphql',
            json={'query': mutation},
            headers={'Authorization': 'Bearer write-token'},
            timeout=5,
        )

        event = json.loads(await asyncio.wait_for(ws.recv(), timeout=3))
        assert event['type'] == 'next'
        assert event['payload']['data']['userUpdated']['displayName'] == 'QA updated'
