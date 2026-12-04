from pathlib import Path
import subprocess
import tempfile
import unittest
import yaml
from PIL import Image, ImageDraw
from render import xml
from render.quality import update_page
from scripts.print_gate import check

class PrintGateTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.root=Path(tmp.name).resolve()
        self.git('init','-q')
        self.path=self.root/'02_pages/page1.xml';self.path.parent.mkdir()
        self.asset=self.root/'04_objects/test/watercolor/test.png';self.asset.parent.mkdir(parents=True)
        Image.new('RGBA',(100,100),'black').save(self.asset)
        self.page=xml.parse('''<page version="2" id="page1" width="300" height="300" dpi="300">
<story format="markdown"/><windows/><render><layer key="a" id="rocks" image="04_objects/test/watercolor/test.png" scale="0.5"/></render></page>''')
        update_page(self.page,self.root)
        self.write();self.git('add','.')
    def git(self,*args):subprocess.run(['git','-C',str(self.root),*args],check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    def write(self):self.path.write_text(xml.serialize(self.page))
    def commit(self):
        self.git('-c','user.name=Test','-c','user.email=test@example.invalid','commit','-qm','baseline')
    def test_staged_good_passes_even_when_working_copy_is_bad(self):
        self.page.find('render/layer').set('scale','2');self.write()
        pages,errors=check(self.root);self.assertEqual(pages,['02_pages/page1.xml']);self.assertEqual(errors,[])
    def test_staged_bad_fails_even_when_working_copy_is_fixed(self):
        self.page.find('render/layer').set('scale','2');self.write();self.git('add','02_pages/page1.xml')
        self.page.find('render/layer').set('scale','0.5');self.write()
        _,errors=check(self.root);self.assertTrue(any('150.0 DPI' in e for e in errors))
    def test_unstaged_png_cannot_satisfy_gate(self):
        self.git('rm','--cached','04_objects/test/watercolor/test.png')
        _,errors=check(self.root);self.assertTrue(any('git add' in e for e in errors))
    def test_mask_pngs_require_index_presence_and_pass_the_same_dpi_gate(self):
        mask=self.root/'05_masks/test/watercolor/P1W1-test-mask.png';mask.parent.mkdir(parents=True)
        Image.new('RGBA',(100,100),'white').save(mask)
        self.page.find('render/layer').set('image',mask.relative_to(self.root).as_posix())
        self.write();self.git('add','02_pages/page1.xml')
        self.assertTrue(any('git add' in e for e in check(self.root)[1]))
        self.git('add','05_masks');self.assertEqual(check(self.root)[1],[])
        self.page.find('render/layer').set('scale','2');self.write();self.git('add','02_pages/page1.xml')
        self.assertTrue(any('150.0 DPI' in e for e in check(self.root)[1]))

    def generated_mask(self):
        from render.masks import generate, sync_ignores
        node=self.page.find('render/layer');node.set('id','P1W1-test-underpaint')
        node.set('silhouetteFill','#FFFFFF');self.write()
        generate(self.root,self.path);sync_ignores(self.root)
        self.git('add','.')
        return self.root/'05_masks/test/watercolor/P1W1-test-mask.png'

    def test_generated_mask_uses_index_recipes_and_sources_without_a_staged_png(self):
        mask=self.generated_mask()
        self.assertEqual(check(self.root)[1],[])
        Image.new('RGBA',(100,100),'red').save(mask)
        Image.new('RGBA',(10,10),'green').save(self.asset)
        catalog=self.root/'05_masks/test/test.yaml';catalog.write_text('broken: working-copy-only')
        self.assertEqual(check(self.root)[1],[])
        self.git('rm','-f','--cached',self.asset.relative_to(self.root).as_posix())
        self.assertTrue(any('neodpovídá hashi' in e for e in check(self.root)[1]))

    def test_mask_source_and_recipe_only_edits_recheck_unchanged_page(self):
        self.generated_mask();self.commit()
        Image.new('RGBA',(100,100),'red').save(self.asset)
        self.git('add',self.asset.relative_to(self.root).as_posix())
        pages,errors=check(self.root)
        self.assertEqual(pages,['02_pages/page1.xml'])
        self.assertTrue(any('neodpovídá hashi' in e for e in errors))
        self.git('reset','-q','HEAD','--',self.asset.relative_to(self.root).as_posix())
        catalog=self.root/'05_masks/test/test.yaml';data=yaml.safe_load(catalog.read_text())
        data['styles']['watercolor']['P1W1-test-mask']['sha256']='0'*64
        catalog.write_text(yaml.safe_dump(data));self.git('add',catalog.relative_to(self.root).as_posix())
        pages,errors=check(self.root)
        self.assertEqual(pages,['02_pages/page1.xml'])
        self.assertTrue(any('neodpovídá hashi' in e for e in errors))
    def test_false_flag_cannot_bypass_changed_page(self):
        self.page.find('printQuality').set('enforceOnCommit','false')
        self.page.find('render/layer').set('scale','2');self.write();self.git('add','02_pages/page1.xml')
        self.assertTrue(any('150.0 DPI' in e for e in check(self.root)[1]))
    def test_existing_page_edit_is_checked_without_opt_in(self):
        self.commit();self.page.find('render/layer').set('scale','2');self.write();self.git('add','02_pages/page1.xml')
        self.assertTrue(any('150.0 DPI' in e for e in check(self.root)[1]))
    def test_shared_png_edit_checks_all_users(self):
        self.page.find('render/layer').set('scale','2');self.write()
        second=self.path.with_name('page2.xml')
        second.write_text(xml.serialize(self.page).replace('id="page1"','id="page2"'))
        self.git('add','.');self.commit()
        Image.new('RGBA',(50,50),'red').save(self.asset);self.git('add',str(self.asset))
        pages,errors=check(self.root)
        self.assertEqual(set(pages),{'02_pages/page1.xml','02_pages/page2.xml'})
        self.assertTrue(any('page1.xml' in e for e in errors))
        self.assertTrue(any('page2.xml' in e for e in errors))
    def test_deleted_png_cannot_hide_behind_working_copy(self):
        self.commit();self.git('rm','--cached',str(self.asset))
        self.assertTrue(any('git add' in e for e in check(self.root)[1]))
    def test_ledger_only_change_is_checked(self):
        from render.resolution import record_generated
        self.commit();record_generated(self.root,self.asset,(20,20))
        self.git('add','orchestrator/raster_provenance.xml')
        pages,errors=check(self.root)
        self.assertEqual(pages,['02_pages/page1.xml']);self.assertTrue(errors)
    def test_unrelated_commit_does_not_block_on_unchanged_legacy_debt(self):
        self.page.find('render/layer').set('scale','2');self.write();self.git('add','.');self.commit()
        (self.root/'notes.txt').write_text('unrelated');self.git('add','notes.txt')
        self.assertEqual(check(self.root),([],[]))
    def test_deleted_page_is_not_checked(self):
        self.commit();self.git('rm',str(self.path))
        self.assertEqual(check(self.root),([],[]))
    def test_legacy_always_on_flag_does_not_block_unchanged_content(self):
        self.page.find('printQuality').set('enforceOnCommit','true')
        self.page.find('render/layer').set('scale','2');self.write();self.git('add','.');self.commit()
        self.assertEqual(check(self.root),([],[]))
    def test_planned_prose_only_page_can_be_committed(self):
        self.page.find('render').clear();self.write();self.git('add','02_pages/page1.xml')
        self.assertEqual(check(self.root),(['02_pages/page1.xml'],[]))
    def test_removing_all_artwork_is_not_a_dpi_failure(self):
        self.page.find('printQuality').set('enforceOnCommit','true');self.write();self.git('add','.');self.commit()
        self.page.find('printQuality').set('enforceOnCommit','false');self.page.find('render').clear()
        self.write();self.git('add','02_pages/page1.xml')
        self.assertEqual(check(self.root)[1],[])

    def test_story_edit_does_not_recheck_unchanged_low_dpi_image(self):
        self.page.find('render/layer').set('scale','2');self.write();self.git('add','.');self.commit()
        self.page.find('story').text='Nový text příběhu.';self.write();self.git('add','.')
        self.assertEqual(check(self.root)[1],[])

    def test_notes_edit_does_not_recheck_unchanged_low_dpi_image(self):
        self.page.find('render/layer').set('scale','2');self.write();self.git('add','.');self.commit()
        self.page.find('render/layer').set('notes','Poznámka bez změny kresby.');self.write();self.git('add','.')
        self.assertEqual(check(self.root)[1],[])

    def test_remembered_layers_visibility_is_not_a_changed_drawing(self):
        self.page.find('render/layer').set('scale','2');self.write();self.git('add','.');self.commit()
        self.page.find('render/layer').set('layersDisabled','false');self.write();self.git('add','.')
        self.assertEqual(check(self.root)[1],[])

    def test_moving_low_dpi_image_is_a_changed_drawing(self):
        self.page.find('render/layer').set('scale','2');self.write();self.git('add','.');self.commit()
        self.page.find('render/layer').set('x','10');self.write();self.git('add','.')
        self.assertTrue(any('150.0 DPI' in e for e in check(self.root)[1]))

    def test_changed_good_layer_does_not_block_on_other_legacy_layer(self):
        self.page.find('render/layer').set('scale','2');self.write();self.git('add','.');self.commit()
        self.page.find('render').append(xml.parse('<layer key="b" id="new" image="04_objects/test/watercolor/test.png" x="220" scale="0.5"/>'))
        self.write();self.git('add','.')
        self.assertEqual(check(self.root)[1],[])

    def test_removing_cover_checks_newly_exposed_low_dpi_image(self):
        self.page.find('render/layer').set('scale','2')
        self.page.find('render').append(xml.parse('<layer key="cover" id="cover"><rule width="200" thickness="200" fill="#FFFFFF"/></layer>'))
        self.write();self.git('add','.');self.commit()
        self.page.find('render').remove(self.page.find("render/layer[@key='cover']"));self.write();self.git('add','.')
        self.assertTrue(any('150.0 DPI' in e for e in check(self.root)[1]))

    def test_missing_or_stale_measurement_metadata_is_not_a_dpi_failure(self):
        self.page.remove(self.page.find('printQuality'));self.write();self.git('add','.')
        self.assertEqual(check(self.root)[1],[])
        update_page(self.page,self.root);self.write();self.git('add','.');self.commit()
        Image.new('RGBA',(100,100),'red').save(self.asset);self.git('add','.')
        self.assertEqual(check(self.root)[1],[])

    def add_description(self):
        self.page.find('windows').append(xml.parse('''<window id="P1W1" version="1">
<geometry type="rectangle" anchor="top_left"><position x="0" y="0"/><size width="300" height="300"/></geometry>
<camera/><scene/><generation output="/my-red-star/03_composition/storyboard/001/P1W1.png"><composition><instruction>Text scény.</instruction></composition></generation>
</window>'''))
        self.page.find('render').append(xml.parse('<layer key="description" id="P1W1-composition" window="P1W1" description="true"><clip x0="0" y0="0" x1="300" y1="300"/></layer>'))

    def test_description_and_text_use_page_dpi(self):
        self.page.find('render').clear();self.add_description()
        self.page.find('render').append(xml.parse('<layer key="text" id="text"><text fontSize="20">Ahoj</text></layer>'))
        self.write();self.git('add','.')
        self.assertEqual(check(self.root)[1],[])
        self.page.set('dpi','150');self.write();self.git('add','.')
        errors=check(self.root)[1]
        self.assertTrue(any('P1W1-composition: 150.0 DPI' in e for e in errors),errors)
        self.assertTrue(any('text: 150.0 DPI' in e for e in errors),errors)

    def test_lower_page_dpi_fails_even_with_high_resolution_source(self):
        self.commit();self.page.set('dpi','150');self.write();self.git('add','.')
        self.assertTrue(any('150.0 DPI' in e for e in check(self.root)[1]))

    def test_scaled_text_raster_loses_dpi(self):
        self.page.find('render').clear()
        self.page.find('render').append(xml.parse('<layer key="text" id="text" scale="2"><text fontSize="20">Ahoj</text></layer>'))
        self.write();self.git('add','.')
        self.assertTrue(any('text: 150.0 DPI' in e for e in check(self.root)[1]))

    def test_description_uses_its_clip_instead_of_artwork_scale(self):
        self.page.find('render').clear();self.add_description()
        self.page.find('render/layer').set('scale','5')
        self.write();self.git('add','.')
        self.assertEqual(check(self.root)[1],[])

    def add_framed_panel(self):
        self.add_description()
        self.page.find('render').remove(self.page.find('render/layer[@key="description"]'))
        layer=self.page.find('render/layer');layer.set('window','P1W1');layer.set('kind','panel');layer.set('scale','1')
        frame=self.root/'04_objects/frames/storyboard/frame.png';frame.parent.mkdir(parents=True)
        image=Image.new('RGBA',(200,200));ImageDraw.Draw(image).rectangle((20,20,180,180),outline='black',width=6)
        image.save(frame)
        geometry=self.page.find('windows/window/geometry')
        geometry.find('size').set('width','80');geometry.find('size').set('height','80')
        geometry.find('position').set('x','10');geometry.find('position').set('y','10')
        self.page.find('render').append(xml.parse('''<layer key="frame" id="frame" window="P1W1"
image="04_objects/frames/storyboard/frame.png" scale="0.5"/>'''))
        self.write();self.git('add','.')

    def test_staged_frame_gap_fails_despite_fixed_working_xml(self):
        self.add_framed_panel();self.commit()
        layer=self.page.find('render/layer');layer.set('scale','0.6');self.write();self.git('add','02_pages/page1.xml')
        layer.set('scale','1');self.write()
        self.assertTrue(any('mezera' in e for e in check(self.root)[1]))

    def test_staged_covered_frame_passes_despite_bad_working_xml(self):
        self.add_framed_panel()
        self.page.find('render/layer').set('scale','0.6');self.write()
        self.assertEqual(check(self.root)[1],[])

    def legacy_frame_gap(self):
        self.add_framed_panel()
        self.page.find('render/layer').set('scale','0.6')
        self.write();self.git('add','.');self.commit()

    def test_story_edit_preserves_unchanged_legacy_frame_gap(self):
        self.legacy_frame_gap()
        self.page.find('story').text='Nový text bez změny kresby.'
        self.write();self.git('add','02_pages/page1.xml')
        self.assertEqual(check(self.root)[1],[])

    def test_changed_other_window_preserves_legacy_frame_gap(self):
        self.legacy_frame_gap()
        self.page.find('windows').append(xml.parse(xml.serialize(
            self.page.find('windows/window')).replace('P1W1','P1W2')))
        self.page.find('render').append(xml.parse('''<layer key="other" id="other" window="P1W2"
image="04_objects/test/watercolor/test.png" scale="0.5" x="220"/>'''))
        self.write();self.git('add','02_pages/page1.xml')
        self.assertEqual(check(self.root)[1],[])

    def test_improving_legacy_frame_coverage_can_leave_old_gap(self):
        self.legacy_frame_gap()
        self.page.find('render/layer').set('scale','0.7')
        self.write();self.git('add','02_pages/page1.xml')
        self.assertEqual(check(self.root)[1],[])

    def test_moving_legacy_gap_fails_even_if_missing_pixel_count_is_unchanged(self):
        self.legacy_frame_gap()
        self.page.find('render/layer').set('x','40')
        self.write();self.git('add','02_pages/page1.xml')
        self.assertTrue(any('mezera' in e for e in check(self.root)[1]))

    def test_new_staged_alpha_hole_fails_alongside_legacy_gap(self):
        self.legacy_frame_gap()
        image=Image.open(self.asset).convert('RGBA')
        ImageDraw.Draw(image).rectangle((40,40,50,50),fill=(255,255,255,0));image.save(self.asset)
        self.git('add',str(self.asset))
        self.assertTrue(any('mezera' in e for e in check(self.root)[1]))

    def test_first_commit_cannot_introduce_frame_gap(self):
        self.add_framed_panel()
        self.page.find('render/layer').set('scale','0.6')
        self.write();self.git('add','02_pages/page1.xml')
        self.assertTrue(any('mezera' in e for e in check(self.root)[1]))

    def test_deleting_panel_still_checks_previously_covered_window(self):
        self.add_framed_panel();self.commit()
        self.page.find('render').remove(self.page.find('render/layer'))
        self.write();self.git('add','02_pages/page1.xml')
        self.assertTrue(any('mezera' in e for e in check(self.root)[1]))

    def test_shared_staged_frame_change_rechecks_unchanged_page(self):
        self.add_framed_panel();self.commit()
        frame=self.root/'04_objects/frames/storyboard/frame.png'
        image=Image.new('RGBA',(220,220));ImageDraw.Draw(image).rectangle((20,20,210,210),outline='black',width=6)
        image.save(frame);self.git('add',str(frame))
        pages,errors=check(self.root)
        self.assertEqual(pages,['02_pages/page1.xml'])
        self.assertTrue(any('mezera' in e for e in errors),errors)

    def test_staged_alpha_hole_fails_even_if_working_png_is_opaque(self):
        self.add_framed_panel();self.commit()
        image=Image.open(self.asset).convert('RGBA')
        ImageDraw.Draw(image).rectangle((40,40,50,50),fill=(255,255,255,0));image.save(self.asset)
        self.git('add',str(self.asset));Image.new('RGBA',(100,100),'white').save(self.asset)
        self.assertTrue(any('mezera' in e for e in check(self.root)[1]))

    def test_removing_fill_role_does_not_disable_commit_check(self):
        self.add_framed_panel();self.commit()
        self.page.find('render/layer').set('kind','object');self.write();self.git('add','02_pages/page1.xml')
        self.assertTrue(any('mezera' in e for e in check(self.root)[1]))
