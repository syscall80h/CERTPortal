import { computed, type Component, type Ref } from 'vue'
import {
  Archive,
  ClipboardList,
  Download,
  FileText,
  FolderLock,
  Mail,
  PencilLine,
  Receipt,
  RotateCw,
} from 'lucide-vue-next'
import type { ActionDrawerConfig, ActionTone, Incident } from '@/types/portal'
import { usePortalStore } from '@/stores/portal'
import { getPortalService } from '@/services/portalService'
import { PROCESS_STEPS, hoursPercent } from '@/domain/incident'
import { formatDate } from '@/domain/format'

export interface CaseAction {
  id: string
  icon: Component
  label: string
  hint: string
  tone: ActionTone
  drawer: ActionDrawerConfig
}

const REASSIGN_TARGET = 'S. Nadeau'

/** The workflow actions offered on a case, with the drawer each one opens. */
export function useCaseActions(incident: Ref<Incident>) {
  const store = usePortalStore()

  function runAction(actionId: string) {
    return () => getPortalService().runAction(actionId, incident.value.id)
  }

  const actions = computed<CaseAction[]>(() => {
    const current = incident.value
    const percent = hoursPercent(current)
    const stepsLeft = PROCESS_STEPS.length - 1 - current.stepIndex

    return [
      {
        id: 'edit-metadata',
        icon: PencilLine,
        label: 'Edit metadata',
        hint: 'Codename, type, priority, client',
        tone: 'default',
        drawer: {
          title: 'Edit case metadata',
          body: 'These fields are synced to TheHive and RTIR when you save.',
          fields: [
            { label: 'Codename', value: current.codename, hint: 'locked after report' },
            { label: 'Incident type', value: current.type, hint: 'DRPS taxonomy' },
            { label: 'Priority', value: current.priority, hint: '4h SLA' },
            { label: 'Client', value: current.client, hint: current.contract },
          ],
          submitLabel: 'Save',
          loadingLabel: 'Syncing TheHive / RTIR…',
          doneTitle: 'Metadata updated',
          doneBody: 'Both source systems acknowledged the change.',
          toast: 'Case metadata saved',
          run: runAction('edit-metadata'),
        },
      },
      {
        id: 'restart-process',
        icon: RotateCw,
        label: 'Restart process',
        hint: 'Wakes up pending tasks',
        tone: 'warn',
        drawer: {
          title: 'Restart process',
          body: 'A restart reschedules blocked tasks and notifies the assigned analysts.',
          fields: [
            { label: 'Affected tasks', value: '2 queued MFT collections', hint: 'blocked 14 min' },
            { label: 'Recipients', value: `${current.lead} + 2 analysts`, hint: 'email + chat' },
          ],
          hasNote: true,
          submitLabel: 'Restart',
          loadingLabel: 'Restarting…',
          doneTitle: 'Process restarted',
          doneBody: 'Tasks will resume as soon as the collector is back online.',
          toast: 'Process restarted · analysts notified',
          run: runAction('restart-process'),
        },
      },
      {
        id: 'generate-report',
        icon: FileText,
        label: 'Generate report',
        hint: 'Preliminary, interim or final',
        tone: 'default',
        drawer: {
          title: 'Generate report',
          body: 'The report is built from validated artefacts, then added to the library.',
          fields: [
            { label: 'Type', value: 'Interim report', hint: 'PDF' },
            { label: 'Scope', value: 'Acquisition + Analysis', hint: '42 artefacts' },
            { label: 'Distribution', value: 'Client + PM', hint: 'SFTP' },
          ],
          submitLabel: 'Generate',
          loadingLabel: 'Building the report…',
          doneTitle: 'Report generated',
          doneBody: 'Version 0.4 added to the library, awaiting review.',
          toast: 'Interim report generated (v0.4)',
          run: runAction('generate-report'),
        },
      },
      {
        id: 'export-timeline',
        icon: Download,
        label: 'Export timeline',
        hint: 'CSV, JSON or Timesketch format',
        tone: 'default',
        drawer: {
          title: 'Export timeline',
          body: 'Exports the consolidated events of the case timeline.',
          fields: [
            { label: 'Format', value: 'Consolidated CSV', hint: 'UTF-8' },
            { label: 'Window', value: `d1 → d+${current.daysOpen}`, hint: '1,284 events' },
          ],
          submitLabel: 'Export',
          loadingLabel: 'Preparing the export…',
          doneTitle: 'Export ready',
          doneBody: 'The file is available in the case documents.',
          toast: 'Timeline exported (CSV)',
          run: runAction('export-timeline'),
        },
      },
      {
        id: 'create-action-plan',
        icon: ClipboardList,
        label: 'Create an action plan',
        hint: 'PDF shared with the client',
        tone: 'default',
        drawer: {
          title: 'Create an action plan (PDF)',
          body: 'The action plan lists the remediation steps and the owners on the client side.',
          fields: [
            { label: 'Template', value: 'Ransomware — remediation', hint: 'v3' },
            { label: 'Client owner', value: current.projectManager, hint: 'PM' },
          ],
          hasNote: true,
          submitLabel: 'Create PDF',
          loadingLabel: 'Generating the PDF…',
          doneTitle: 'Action plan created',
          doneBody: 'PDF ready to drop on the client SFTP.',
          toast: 'Action plan (PDF) created',
          run: runAction('create-action-plan'),
        },
      },
      {
        id: 'create-sftp',
        icon: FolderLock,
        label: 'Create an SFTP space',
        hint: 'Secure drop for report / action plan',
        tone: 'default',
        drawer: {
          title: 'Create an SFTP space',
          body: 'An encrypted space is created for the client, with automatic drops of reports and action plans.',
          fields: [
            { label: 'Client', value: current.client, hint: '1 account' },
            { label: 'Initial content', value: 'Preliminary report + action plan', hint: '2 files' },
            { label: 'Expiry', value: '30 days', hint: 'renewable' },
          ],
          submitLabel: 'Create space',
          loadingLabel: 'Provisioning the space…',
          doneTitle: 'SFTP space created',
          doneBody: 'Credentials were sent to the PM over an encrypted channel.',
          toast: 'SFTP space provisioned',
          run: runAction('create-sftp'),
        },
      },
      {
        id: 'send-email',
        icon: Mail,
        label: 'Automatic email',
        hint: 'Report, follow-up or case closure',
        tone: 'default',
        drawer: {
          title: 'Automatic email',
          body: 'Templates pre-approved by the coordinator. Sending is logged on the case.',
          fields: [
            { label: 'Template', value: 'Interim report delivery', hint: 'EN' },
            { label: 'Recipients', value: `${current.projectManager} · client CISO`, hint: '2' },
          ],
          hasNote: true,
          submitLabel: 'Send',
          loadingLabel: 'Sending…',
          doneTitle: 'Email sent',
          doneBody: 'A copy is archived in the case activity log.',
          toast: 'Delivery email sent',
          run: runAction('send-email'),
        },
      },
      {
        id: 'generate-wdn',
        icon: Receipt,
        label: 'Generate a WDN',
        hint: 'Work delivery note for billing',
        tone: 'default',
        drawer: {
          title: 'Generate a WDN',
          body: 'The WDN consolidates validated hours per analyst over the billing period.',
          fields: [
            { label: 'Period', value: 'August — September 2026', hint: 'Q3' },
            { label: 'Validated hours', value: `${current.hoursUsed}h / ${current.hoursBudget}h`, hint: `${percent}%` },
          ],
          submitLabel: 'Generate WDN',
          loadingLabel: 'Consolidating hours…',
          doneTitle: 'WDN generated',
          doneBody: 'Sent to finance control to issue the invoice.',
          toast: 'WDN generated and sent',
          run: runAction('generate-wdn'),
        },
      },
      {
        id: 'close-case',
        icon: Archive,
        label: 'Close the case',
        hint: 'Moves to cleaning, then billing',
        tone: 'danger',
        drawer: {
          title: 'Close the case',
          body: 'Closing starts artefact cleaning, then moves the case to billing. This cannot be undone.',
          fields: [
            { label: 'Remaining steps', value: `${stepsLeft} to validate`, hint: 'blocking' },
            { label: 'Final report', value: 'In review', hint: 'v0.9' },
          ],
          hasNote: true,
          submitLabel: 'Close case',
          loadingLabel: 'Closing…',
          doneTitle: 'Case closed',
          doneBody: 'The case moves to cleaning; billing starts once it is validated.',
          toast: 'Case moved to closure',
          run: async () => {
            await runAction('close-case')()
            await store.setIncidentStatus(current.id, 'cleaning')
          },
        },
      },
    ]
  })

  const reassign = computed<ActionDrawerConfig>(() => ({
    title: 'Reassign case lead',
    body: 'The new lead receives the full history and becomes responsible for the SLA.',
    fields: [
      { label: 'Current lead', value: incident.value.lead, hint: `since ${formatDate(incident.value.openedOn)}` },
      { label: 'New lead', value: `${REASSIGN_TARGET} — on-call`, hint: '62% available' },
    ],
    hasNote: true,
    submitLabel: 'Reassign',
    loadingLabel: 'Transferring the case…',
    doneTitle: 'Case reassigned',
    doneBody: `${REASSIGN_TARGET} is now case lead.`,
    toast: `Case lead reassigned to ${REASSIGN_TARGET}`,
    run: async () => {
      await runAction('reassign')()
      await store.updateIncident(incident.value.id, { lead: REASSIGN_TARGET })
    },
  }))

  return { actions, reassign }
}
