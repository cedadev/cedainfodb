from django.contrib import admin
from django.contrib.admin import SimpleListFilter
# from django.contrib.gis import admin
from .models import *
from .filters import MountpointFilter

from django.utils.safestring import mark_safe

from .forms import *

from django import forms
from django.db import models


@admin.register(Person)
class PersonAdmin(admin.ModelAdmin):
    ordering = ('name',)
    list_display = ('name', 'username', 'email')

admin.site.register(ServiceKeyword)


# For the service admin we need a form with hosts listed in alphabetical order.
# Create a custom form, then use it in the ServiceAdmin class
class ServiceAdminForm(forms.ModelForm):
    pass


# host = forms.ModelChoiceField(Host.objects.all().order_by('hostname'))
#    lemons = forms.CharField(max_length=80, label='snow')
#   documentationLink = forms.CharField(max_length=80, label='snow 2')

#    class Meta:
#        model = Service

class ServiceAdmin(admin.ModelAdmin):
    form = ServiceAdminForm
    list_display = ('name', 'summary', 'host', 'active')
    #    list_editable=('active',)
    list_filter = ('externally_visible', 'active', 'host')
    search_fields = ('description', 'name')
    ordering = ('-active', 'name')
    filter_horizontal = ('dependencies',)
##admin.site.register(Service, ServiceAdmin)


class ServiceHostFilter(SimpleListFilter):
    title = 'Host'
    parameter_name = 'Host'

    def lookups(self, request, model_admin):
##        hosts = set([c.host for c in model_admin.model.objects.all()])
        hosts = set([c.host for c in model_admin.model.objects.filter(status='production')])
        hosts = list(hosts)
        hosts.sort(key=lambda x: x.name)
        return [(c.id, c.name) for c in hosts]

    def queryset(self, request, queryset):

        if self.value():
            return queryset.filter(host__id__exact=self.value())
        else:
            return queryset


class ManagerFilterProduction(SimpleListFilter):
    title = 'Manager (production only)'
    parameter_name = 'manager'

    def lookups(self, request, model_admin):
        users = set([c.service_manager for c in model_admin.model.objects.filter(status='production')])
        if None in users: users.remove(None)
        #
        #       Sort results
        #
        users = list(users)
        users.sort(key=lambda x: x.name)

        pcount = {}

        for u in users:
            pcount[u.username] = len(model_admin.model.objects.filter(service_manager__username=u.username).filter(status='production'))
    
        return [(c.id, c.name + ' (%s)' % (pcount[c.username])) for c in users]

    def queryset(self, request, queryset):

        if self.value():
            return queryset.filter(service_manager__id__exact=self.value())
        else:
            return queryset


class ManagerFilterAll(SimpleListFilter):
    title = 'Manager (production)'
    parameter_name = 'manager'

    def lookups(self, request, model_admin):
        users = set([c.service_manager for c in model_admin.model.objects.all()])
        if None in users: users.remove(None)
        #
        #       Sort results
        #
        users = list(users)
        users.sort(key=lambda x: x.name)

        pcount = {}

        for u in users:
            pcount[u.username] = len(model_admin.model.objects.filter(service_manager__username=u.username).filter(status='production'))
    
        return [(c.id, c.name + ' (%s)' % (pcount[c.username])) for c in users]

    def queryset(self, request, queryset):

        if self.value():
            return queryset.filter(service_manager__id__exact=self.value())
        else:
            return queryset




class OwnerFilterProduction(SimpleListFilter):
    title = 'Owner (production only)'
    parameter_name = 'owner'

    def lookups(self, request, model_admin):
        users = set([c.owner for c in model_admin.model.objects.filter(status='production')])
        if None in users: users.remove(None)
        #
        #       Sort results
        #
        users = list(users)
        users.sort(key=lambda x: x.username)

        count = {}
        for u in users:
            count[u.username] = len(model_admin.model.objects.filter(owner__username=u.username).filter(status='production'))

        return [(c.id, c.name + ' (%s)' % count[c.username]) for c in users]

    def queryset(self, request, queryset):

        if self.value():
            return queryset.filter(owner__id__exact=self.value())
        else:
            return queryset


class ProductionDeploymentFilter(SimpleListFilter):
    title = 'Production deployments'
    parameter_name = 'deployment'

    def lookups(self, request, model_admin):
 
        return [('pages', 'GitHub pages'), ('vm', 'VM'), ('k8s', 'Kubernetes')]

    def queryset(self, request, queryset):

        if self.value() == 'vm':
            return NewService.objects.exclude(host__name__startswith='00').filter(status='production')
 
        elif self.value() == 'pages':
            return queryset.filter(status='production').filter(host__name='00 GitHub Pages')
        elif self.value() == 'k8s':
            return queryset.filter(status='production').filter(host__name='00 kubernetes')
        else:
            return queryset

class VMStatusFilter(SimpleListFilter):
    title = 'VM status'
    parameter_name = 'vmstatus'

    def lookups(self, request, model_admin):
        vms = set([c.host.status for c in model_admin.model.objects.all()])
        if None in vms: vms.remove(None)
        #
        #       Sort results
        #
        vms = list(vms)
        vms.sort()

        count = {}
        for u in vms:
            count[u] = len(model_admin.model.objects.filter(host__status=u))

        return [(c, c + ' (%s)' % count[c]) for c in vms]

    def queryset(self, request, queryset):

        if self.value():
            return queryset.filter(host__status__exact=self.value())
        else:
            return queryset


class LinkInline(admin.TabularInline):
    model = Link
    extra = 0

@admin.register(NewService)
class NewServiceAdmin(admin.ModelAdmin):
    #    def wikiLink(self):
    #        url = self.documentation
    #
    #    if url:
    #            return mark_safe('<a href="%s">Wiki</a>' % (url))
    #        else:
    #        return ''
    #
    #    wikiLink.allow_tags = True
    #    wikiLink.short_description = 'Wiki'

    inlines = [LinkInline]
    def availability(self):
        tolerance = self.availability_tolerance
        return tolerance

    def system_manager(self):
        if self.host.name.startswith('legacy:'):
            return ''
        else:
            return self.host.patch_responsible

    system_manager.admin_order_field = "host__patch_responsible__username"
    
    def docs(self):

        if self.link_set.all():
            return format_html(mark_safe('<a href="/admin/cedainfoapp/link/?service__id__exact=%s" title="View Helpscout documentation">Links</a>' % (self.id)))

            return format_html(mark_safe('<a href="%s" title="View Helpscout documentation">Helpscout</a>' % (self.documentation)))
        else:
            return ''
    docs.admin_order_field = "documentation"

    def url(self):
        if self.url:
            return format_html(mark_safe('<a href="%s" title="Service url">%s</a>' % (self.url, self.url)))
        else:
            return ''
    docs.admin_order_field = "url"

    def vm_name (self):

        if self.host.status == 'retired':
            color = 'red'
        elif not self.host.dns_ok():
            color = 'red'
        else:
            color = 'none'
        
        return format_html('<a href="/admin/cedainfoapp/vm/%s/" title="Status: %s"><span style="color: %s;">%s</span></a>' % (self.host.id, self.host.status, color, self.host.name))
    vm_name.admin_order_field = "host__name"
    
    
    def vm_os (self):

        return self.host.os_required
        
        
    vm_os.admin_order_field = "host__os_required"
    vm_os. short_description = "OS"
    
    list_display = ('name', 'startdate', docs, vm_name, url, 'review_status', 'last_reviewed', 'visibility', 'status', 'priority','service_manager', 'owner')
#    list_editable = ('priority',)
    list_filter = ('visibility', 'priority', 'status', 'keywords', ManagerFilterProduction, OwnerFilterProduction, ServiceHostFilter, VMStatusFilter, ProductionDeploymentFilter)
    search_fields = ('description', 'review_info', 'name', 'url', 'host__name')
    ordering = ('name',)

    filter_horizontal = ('keywords',)

    formfield_overrides = {
        models.URLField: {'widget': TextInput(attrs={'size': '100'})},
        models.CharField: {'widget': TextInput(attrs={'size': '80'})},
    }





@admin.register(Tenancy)
class TenancyAdmin(admin.ModelAdmin):
    list_display = ('name', 'summary')
    




@admin.register(VMRequest)
class VMRequestAdmin(admin.ModelAdmin):
    list_display = (
    'coloured_vm_name', 'action_links', 'type', 'operation_type', 'internal_requester', 'patch_responsible',
    'date_required', 'timestamp', 'request_type', 'request_status', 'vm_link',)
    list_filter = ('type', 'operation_type', 'request_status', 'patch_responsible', MountpointFilter)
    search_fields = ('vm_name',)

    # readonly_fields = ('request_status',)
    # order vm dropdown by name

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "internal_requester":
            kwargs["queryset"] = User.objects.order_by('username')

        return super(VMRequestAdmin, self).formfield_for_foreignkey(db_field, request, **kwargs)


@admin.register(VM)
class VMAdmin(admin.ModelAdmin):

    def os (self):
        return self.os_required
    os. short_description = "OS"
    os.admin_order_field = "os_required"

    def service_count (self):

        production_services_count = len(NewService.objects.filter(host_id=self.id, status='production')) 
        
        if self.dns_ok():
            if production_services_count > 0:
                return format_html('<a href="/admin/cedainfoapp/newservice/?host=%s&status__exact=production">%s</a>' % (self.id, production_services_count))          
            else:
                return format_html('<a href="/admin/cedainfoapp/newservice/?host=%s">%s</a>' % (self.id, production_services_count))          
        
        else:
            if production_services_count == 0:
                return format_html('<a href="/admin/cedainfoapp/newservice/?host=%s">%s</a></span>' % (self.id, production_services_count))
            else:
                return format_html('<a href="/admin/cedainfoapp/newservice/?host=%s&status__exact=production"><span style="color:red;">** %s **</a></span>' % (self.id, production_services_count))

#        return production_services_count
    
#    service_count.admin_order_field = "_service_count"
    
    list_display = (
    'coloured_vm_name',  service_count, 'type', 'operation_type', 'internal_requester', 'patch_responsible',
    'timestamp', 'status', 'end_of_life',  os, 'ping_last_ok')
    list_filter = ('type', 'operation_type', 'status', 'patch_responsible', MountpointFilter, 'os_required')
    search_fields = ('name',)
    

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "internal_requester":
            kwargs["queryset"] = User.objects.order_by('username')

        return super(VMAdmin, self).formfield_for_foreignkey(db_field, request, **kwargs)


@admin.register(Link)
class LinkAdmin(admin.ModelAdmin):
    
    list_display = ('url', 'type', 'description', 'service', 'updated_at')
    list_filter = ('type',)
    search_fields = ('url','description')
    