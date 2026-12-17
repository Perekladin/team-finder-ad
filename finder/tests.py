from django.test import TestCase, override_settings

from .models import Project, Skill, User


@override_settings(
    STORAGES={'default': {'BACKEND': 'django.core.files.storage.InMemoryStorage'},
              'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'}},
    PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'],
)
class FinderTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user('one@example.org', name='Юля', surname='Котова')
        self.other = User.objects.create_user('two@example.org', name='Ян', surname='Иванов')
        self.project = Project.objects.create(owner=self.owner, name='Demo')
        self.url = f'/projects/{self.project.pk}/'
        self.profile = f'/users/{self.owner.pk}/'

    def test_account(self):
        credentials = dict(email='new@example.org', password='My-Test-3264')
        response = self.client.post(
            '/users/register/', dict(credentials, name='Анна', surname='Ли'))
        self.assertRedirects(response, '/users/login/')
        self.assertRedirects(self.client.post('/users/login/', credentials), '/projects/list/')
        user = User.objects.get(email=credentials['email'])
        self.assertTrue(user.avatar.size)
        response = self.client.post('/users/change-password/', dict(
            old_password=credentials['password'], new_password1='Other-345abc',
            new_password2='Other-345abc'))
        self.assertRedirects(response, f'/users/{user.pk}/')
        self.assertEqual(self.client.get('/users/edit-profile/').status_code, 200)

    def test_profile(self):
        self.client.force_login(self.owner)
        form = self.client.get('/users/edit-profile/').context['form']
        self.assertFalse(form.is_bound)
        self.assertEqual(form['name'].value(), self.owner.name)
        self.assertEqual(form['surname'].value(), self.owner.surname)
        data = dict(name='Юля', surname='Ли', phone='89123456789')
        self.assertRedirects(self.client.post('/users/edit-profile/', data), self.profile)
        self.client.force_login(self.other)
        data.update(phone='+79123456789', github_url='https://github.com.example.com/')
        errors = self.client.post('/users/edit-profile/', data).context['form'].errors
        self.assertEqual(set(errors), {'phone', 'github_url'})

    def test_projects(self):
        self.client.force_login(self.other)
        response = self.client.post('/projects/create-project/', {'name': 'New', 'status': 'open'})
        new = self.other.owned_projects.get()
        self.assertRedirects(response, f'/projects/{new.pk}/')
        self.assertTrue(new.participants.contains(self.other))
        for action in ('complete/', 'edit/', 'skills/add/'):
            self.assertEqual(self.client.post(self.url + action).status_code, 403)
        for expected in [True, False]:
            result = self.client.post(self.url + 'toggle-participate/').json()
            self.assertEqual(result['participant'], expected)
        self.client.force_login(self.owner)
        result = self.client.post(self.url + 'complete/').json()
        self.assertEqual(result['project_status'], 'closed')

    def test_favorites(self):
        self.assertEqual(self.client.get('/projects/favorites/').status_code, 302)
        self.client.force_login(self.other)
        self.assertTrue(self.client.post(self.url + 'toggle-favorite/').json()['favorited'])
        users = self.client.get('/users/list/?filter=owners-of-favorite-projects')
        self.assertEqual(list(users.context['page_obj']), [self.owner])
        self.assertFalse(self.client.post(self.url + 'toggle-favorite/').json()['favorited'])

    def test_skills(self):
        self.client.force_login(self.owner)
        for url in (self.profile, self.url):
            add = url + 'skills/add/'
            result = self.client.post(add, {'name': 'C++'}, content_type='application/json').json()
            pk = result['skill_id']
            self.assertFalse(self.client.post(add, {'skill_id': pk}).json()['added'])
            self.assertEqual(self.client.get(url).status_code, 200)
            self.assertTrue(self.client.post(url + f'skills/{pk}/remove/').json()['removed'])
        self.assertEqual(Skill.objects.count(), 1)
        self.assertEqual(self.client.get('/users/skills/?q=c').json()[0]['name'], 'C++')

    def test_pages(self):
        Project.objects.bulk_create([Project(owner=self.owner, name=str(i)) for i in range(12)])
        self.assertEqual(len(self.client.get('/projects/list/').context['page_obj']), 12)
        self.assertEqual(list(self.client.get('/projects/list/?page=2').context['page_obj']),
                         [self.project])
        for url in (self.profile, self.url, '/users/list/', '/users/register/'):
            self.assertEqual(self.client.get(url).status_code, 200)

    def test_skill_filters(self):
        skill = Skill.objects.create(name='C++')
        self.project.skills.add(skill)
        self.owner.skills.add(skill)
        for url, expected in [('/users/list/', self.owner), ('/projects/list/', self.project)]:
            response = self.client.get(url, {'skill': 'C++'})
            self.assertEqual(list(response.context['page_obj']), [expected])
            self.assertFalse(self.client.get(url, {'skill': 'C'}).context['page_obj'])

    def test_admin(self):
        admin = User.objects.create_superuser('admin@example.org', name='Admin', surname='Test')
        self.client.force_login(admin)
        for path in ('add/', f'{self.owner.pk}/change/', f'{self.owner.pk}/password/'):
            self.assertEqual(self.client.get('/admin/finder/user/' + path).status_code, 200)

    def test_guest_access(self):
        for url in ('/projects/list/', '/project/list/'):
            response = self.client.get(url)
            self.assertContains(response, self.project.name)
            self.assertNotContains(response, 'href="/projects/create-project')
        for path in ('/users/edit-profile/', '/users/change-password/',
                     '/projects/create-project/', self.url + 'edit/'):
            self.assertRedirects(self.client.get(path), '/users/login/?next=' + path)
        for action in ('complete/', 'toggle-participate/', 'toggle-favorite/', 'skills/add/'):
            self.assertEqual(self.client.post(self.url + action).status_code, 302)
        self.assertFalse(self.project.participants.exists())

    def test_email_change(self):
        self.client.force_login(self.owner)
        data = dict(name='Юля', surname='Котова', email=self.other.email)
        response = self.client.post('/users/edit-profile/', data)
        self.assertIn('email', response.context['form'].errors)
        data['email'] = 'updated@example.org'
        self.assertRedirects(self.client.post('/users/edit-profile/', data), self.profile)
        self.owner.refresh_from_db()
        self.assertEqual(self.owner.email, data['email'])

    def test_user_filters(self):
        fan = User.objects.create_user('fan@example.org', name='Илья', surname='Ли')
        member = User.objects.create_user('member@example.org', name='Анна', surname='Ли')
        self.other.favorites.add(self.project)
        joined = Project.objects.create(name='Joined', owner=member)
        joined.participants.add(self.other)
        mine = Project.objects.create(name='Mine', owner=self.other)
        mine.participants.add(self.owner)
        fan.favorites.add(mine)
        self.client.force_login(self.other)
        for key, expected in (
            ('owners-of-favorite-projects', self.owner),
            ('owners-of-participating-projects', member),
            ('interested-in-my-projects', fan),
            ('participants-of-my-projects', self.owner),
        ):
            with self.subTest(key=key):
                response = self.client.get('/users/list/', {'filter': key})
                self.assertEqual(list(response.context['page_obj']), [expected])
