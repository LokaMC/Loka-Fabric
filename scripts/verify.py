"""Check assembled contents, required dependencies, shared settings and defaults."""
from pathlib import Path
import hashlib, io, json, re, zipfile

ROOT = Path(__file__).resolve().parents[1]
indexes, contents = [], []
for edition in ('loka-fabric', 'loka-fabric-plus'):
    folder = ROOT / 'packs' / edition / '26.3'
    index = json.loads((folder / 'modrinth.index.json').read_text())
    indexes.append(index)
    assert not any('nochatreports' in f['path'].lower() for f in index['files'])
    assert not any(name in f['path'].lower() for f in index['files']
                   for name in ('entity_texture_features', 'entity_model_features'))
    assert index['dependencies']['minecraft'] == '26.3'
    assert all(f['env']['client'] == 'required' for f in index['files'])
    metadata = json.loads((folder / 'metadata/version-fields.json').read_text())
    with zipfile.ZipFile(ROOT / 'out' / metadata['primary_file']) as z:
        assert z.testzip() is None
        assert not any('nochatreports' in n.lower() for n in z.namelist())
        assert not any(name in n.lower() for n in z.namelist()
                       for name in ('entity_texture_features', 'entity_model_features'))
        with zipfile.ZipFile(io.BytesIO(z.read('overrides/resourcepacks/Loka Interface.zip'))) as interface:
            assert not any('nochatreports' in n.lower() for n in interface.namelist())
        assert len(z.namelist()) == len(set(z.namelist()))
        assert json.loads(z.read('modrinth.index.json')) == index
        overrides = json.loads((folder / 'overrides-manifest.json').read_text())
        assert set(z.namelist()) == {'modrinth.index.json', *overrides}
        for name, record in overrides.items():
            assert hashlib.sha512(z.read(name)).hexdigest() == record['sha512']
        options = dict(line.split(':', 1) for line in z.read('overrides/options.txt').decode().splitlines() if ':' in line)
        assert (options['overrideWidth'], options['overrideHeight'], options['guiScale']) == ('1280', '720', '0')
        assert 'JermsyBoy' not in options['resourcePacks']
        assert not json.loads(z.read('overrides/config/minihud.json'))['Generic']['mainRenderingToggle']['enabled']
        assert "B:modpack_mode = 'true';" in z.read('overrides/config/fancymenu/options.txt').decode()
        rpc = json.loads(z.read('overrides/config/craftpresence.json'))
        assert rpc['displaySettings']['presenceData']['appName'] == 'Loka Minecraft'
        for key in ('detectBiomeData', 'detectDimensionData', 'detectWorldData', 'enableJoinRequests',
                    'detectATLauncherInstance', 'detectCurseManifest', 'detectMCUpdaterInstance'):
            assert rpc['generalSettings'][key] is False
        assert rpc['biomeSettings']['biomeData']['default']['textOverride'] == 'Forge Your Story'
        assert rpc['dimensionSettings']['dimensionData']['default']['textOverride'] == 'Forge Your Story'
        assert index['versionId'] == metadata['version_number']
        assert json.loads(z.read('overrides/config/packbranding/config.json'))['packVersion'] == metadata['version_number'].split('+', 1)[0]
        with zipfile.ZipFile(io.BytesIO(z.read('overrides/mods/loka-ui-1.0.4.jar'))) as ui:
            ui_metadata = json.loads(ui.read('fabric.mod.json'))
            assert ui_metadata == json.loads((ROOT / 'mods/loka-ui/src/main/resources/fabric.mod.json').read_bytes())
            assert ui.read(ui_metadata['icon']) == (ROOT / 'assets/branding/loka-fabric/icon.png').read_bytes()
            mixins = json.loads(ui.read('loka_ui.mixins.json'))['client']
            assert {'SidebarMixin', 'MenuPanoramaBackgroundMixin', 'LevelLoadingScreenMixin', 'ConnectionLoadingBackgroundMixin',
                    'MenuListBackgroundMixin', 'FancyMenuEnableMixin'} <= set(mixins)
            assert ui.read('assets/loka_ui/textures/gui/loading_colosseum.png') == (ROOT / 'assets/loading/Colosseum.png').read_bytes()
            assert ui.read('assets/loka_ui/textures/gui/menu_slate.png') == (ROOT / 'assets/menus/SlateBG.png').read_bytes()
            assert ui.read('assets/loka_ui/textures/gui/loka_watermark.png') == z.read('overrides/config/fancymenu/assets/loka_logo_watermark.png')
            assert 'assets/loka_ui/textures/gui/loading_deep_dark.png' not in ui.namelist()
        for layout in ('loka_title_screen.txt', 'loka_singleplayer_background.txt',
                       'join_multiplayer_screen_layout.txt', 'drippy_loading_overlay_layout.txt',
                       'loka_pre_world_video.txt'):
            text = z.read(f'overrides/config/fancymenu/customization/{layout}').decode()
            assert re.search(r'customization\s*\{\s*action\s*=\s*backgroundoptions\s*\n\s*keepaspectratio\s*=\s*true\s*\n\s*\}', text)
        drippy = z.read('overrides/config/fancymenu/customization/drippy_loading_overlay_layout.txt').decode()
        assert 'assets/loading-colosseum.png' in drippy and 'assets/loka_logo_full.png' in drippy
        assert 'instance_identifier = loka_loading_watermark' in drippy and 'anchor_point = bottom-left' in drippy
        universal = z.read('overrides/config/fancymenu/customization/loka_pre_world_video.txt').decode()
        assert 'fancymenu_loading_requirement_is_world_loaded][requirement_mode:if_not]' in universal
        assert 'overrides/config/fancymenu/assets/loading-deep-dark.png' not in z.namelist()
        assert 'background_type = video' in z.read('overrides/config/fancymenu/customization/loka_singleplayer_background.txt').decode()
        contents.append({n: z.read(n) for n in z.namelist() if n.startswith('overrides/')})
        print(f'{index["name"]}: index, override hashes, integrity and defaults passed')
expanded = {f['path']: f for f in indexes[1]['files']}
assert all(expanded.get(f['path']) == f for f in indexes[0]['files'])
branded = {'overrides/config/packbranding/config.json', 'overrides/config/packbranding/icon.png', 'overrides/config/drippyloadingscreen/options.txt', 'overrides/config/craftpresence.json'}
for name, data in contents[0].items():
    assert name in contents[1]
    if name not in branded:
        assert contents[1][name] == data, f'Shared override differs: {name}'
print('Expanded edition includes every base file; shared overrides are identical except declared branding.')
