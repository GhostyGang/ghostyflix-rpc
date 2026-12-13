from urllib.parse import parse_qs, urlparse

from ghostyflix_rpc.artwork import prepare_discord_artwork


def test_cover_fit_is_disabled_by_default():
    source = 'https://images.example/poster.jpg?size=large#preview'
    assert prepare_discord_artwork(source) == 'https://images.example/poster.jpg?size=large'


def test_cover_fit_pads_public_artwork_into_square():
    source = 'https://images.example/poster.jpg'
    result = prepare_discord_artwork(source, fit_full_cover=True)
    parsed = urlparse(result)
    params = parse_qs(parsed.query)

    assert parsed.netloc == 'wsrv.nl'
    assert params['url'] == [source]
    assert params['fit'] == ['contain']
    assert params['w'] == ['512']
    assert params['h'] == ['512']


def test_cover_fit_leaves_private_hosts_unmodified():
    source = 'http://192.168.1.20:8096/Items/abc/Images/Primary'
    assert prepare_discord_artwork(source, fit_full_cover=True) == source


def test_cover_fit_leaves_urls_with_credentials_unmodified():
    source = 'https://images.example/poster.jpg?api_key=private-value'
    assert prepare_discord_artwork(source, fit_full_cover=True) == source
