import unittest
from refresh_target import (
    allowed_delta,
    kernel_rebuild_required,
    REVIEWED_THEME_REFRESH,
)


class TargetRefreshBoundaryTests(unittest.TestCase):
    def test_only_the_reviewed_theme_digest_pair_is_accepted(self):
        name = 'scripts/theme_customizations.py'
        old, new = REVIEWED_THEME_REFRESH
        self.assertEqual(allowed_delta({name: old}, {name: new}), [name])
        for before, after in [('unreviewed', new), (old, 'unreviewed')]:
            with self.subTest(before=before, after=after), self.assertRaises(RuntimeError):
                allowed_delta({name: before}, {name: after})

    def test_kernel_and_controller_fixes_preserve_compiler_identity(self):
        old = {
            'sources.json': 'same',
            'scripts/prepare.py': 'same',
            'experiments/turboacc/mt7987-wed-kernel.patch': 'old',
        }
        new = dict(old, **{
            'experiments/turboacc/mt7987-wed-kernel.patch': 'fixed',
            'package/example/files/controller': 'new',
        })
        self.assertEqual(len(allowed_delta(old, new)), 2)

    def test_source_pin_or_host_compiler_preparation_change_is_never_accepted(self):
        for name in [
            'sources.json',
            'scripts/prepare.py',
            'scripts/environment.sh',
            'experiments/turboacc/sources.json',
        ]:
            with self.subTest(name=name), self.assertRaises(RuntimeError):
                allowed_delta({name: 'old'}, {name: 'different'})

    def test_both_usb3_variant_transitions_are_allowed(self):
        name = 'build-variant.json'
        baseline = 'e8fe29b8edae2ec84e1f9a85ef5c571ffca965ded7c1d8719a0544cc06d0f151'
        patched = '2eb87f6313ba6802faec3117c76084dcab9d5d39a583a4c8b7d11375dac6297f'
        self.assertEqual(allowed_delta({name: baseline}, {name: patched}), [name])
        self.assertEqual(allowed_delta({name: patched}, {name: baseline}), [name])
        for before, after in [(baseline, 'arbitrary'), ('arbitrary', patched)]:
            with self.subTest(before=before, after=after), self.assertRaises(RuntimeError):
                allowed_delta({name: before}, {name: after})

    def test_kernel_clean_is_required_for_either_usb3_variant_transition(self):
        self.assertTrue(kernel_rebuild_required(['build-variant.json'], []))

    def test_kernel_clean_is_required_for_patch_or_kernel_config_changes(self):
        self.assertTrue(kernel_rebuild_required(['drivers/example.patch'], []))
        self.assertTrue(kernel_rebuild_required([], ['CONFIG_KERNEL_X=y']))

    def test_kernel_clean_is_not_required_for_non_kernel_changes(self):
        self.assertFalse(kernel_rebuild_required(['package/example/files/app'], []))
        self.assertFalse(kernel_rebuild_required([], ['CONFIG_PACKAGE_example=y']))


if __name__ == '__main__':
    unittest.main()
